package com.zingsquad.app.data

import com.zingsquad.app.BuildConfig
import com.google.gson.Gson
import com.google.gson.annotations.SerializedName
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.nio.charset.StandardCharsets

private const val CONNECT_TIMEOUT_MS = 5_000
private const val READ_TIMEOUT_MS = 5_000
private const val MAX_RESPONSE_BYTES = 1_048_576

data class ClubSummary(
    @SerializedName("club_id") val clubId: String,
    val name: String,
    val sport: String,
    val city: String,
    val tagline: String,
    @SerializedName("athlete_ids") val athleteIds: List<String>,
    @SerializedName("follower_count") val followerCount: Int,
    @SerializedName("post_count") val postCount: Int
)

data class ClubListResponse(
    val clubs: List<ClubSummary>,
    val total: Int,
    @SerializedName("sport_filter") val sportFilter: String? = null
)

data class PostDto(
    @SerializedName("post_id") val postId: String,
    @SerializedName("author_id") val authorId: String,
    @SerializedName("club_id") val clubId: String,
    val sport: String,
    val headline: String,
    val stats: Map<String, Any> = emptyMap(),
    val tags: List<String> = emptyList(),
    val likes: Int = 0,
    @SerializedName("created_at") val createdAt: String = ""
)

data class FeedItemDto(
    val post: PostDto,
    val reason: String,
    val score: Int
)

data class FeedResponse(
    @SerializedName("user_id") val userId: String,
    val items: List<FeedItemDto>,
    val source: String,
    @SerializedName("followed_club_ids") val followedClubIds: List<String>
)

data class LikeResponse(
    @SerializedName("post_id") val postId: String,
    val likes: Int
)

data class FollowClubResponse(
    @SerializedName("user_id") val userId: String,
    @SerializedName("club_id") val clubId: String,
    @SerializedName("follower_count") val followerCount: Int,
    @SerializedName("already_following") val alreadyFollowing: Boolean,
    @SerializedName("followed_club_ids") val followedClubIds: List<String>
)

data class CreatePostPayload(
    @SerializedName("author_id") val authorId: String,
    @SerializedName("club_id") val clubId: String,
    val sport: String,
    val headline: String,
    val stats: Map<String, Any> = emptyMap(),
    val tags: List<String> = emptyList()
)

private data class FollowClubPayload(
    @SerializedName("user_id") val userId: String
)

/**
 * Lightweight HTTP client for the ZingSquad FastAPI backend.
 *
 * Enforces 5s connect/read timeouts and a 1 MiB response ceiling so callers
 * never block indefinitely or exhaust heap on malformed responses.
 */
object ZingSquadApiClient {
    private val gson = Gson()
    private val baseUrl: String
        get() = BuildConfig.ZING_SQUAD_API_URL.trimEnd('/')

    suspend fun getClubs(sport: String? = null): Result<ClubListResponse> =
        request("GET", buildClubsPath(sport), null, ClubListResponse::class.java)

    suspend fun getFeed(userId: String, limit: Int = 20): Result<FeedResponse> {
        val encodedUser = encode(userId)
        val safeLimit = limit.coerceIn(1, 50)
        return request("GET", "/v1/feed?user_id=$encodedUser&limit=$safeLimit", null, FeedResponse::class.java)
    }

    suspend fun createPost(payload: CreatePostPayload): Result<PostDto> =
        request("POST", "/v1/posts", gson.toJson(payload), PostDto::class.java)

    suspend fun likePost(postId: String): Result<LikeResponse> =
        request("POST", "/v1/posts/${encode(postId)}/like", "{}", LikeResponse::class.java)

    suspend fun followClub(clubId: String, userId: String): Result<FollowClubResponse> =
        request(
            "POST",
            "/v1/clubs/${encode(clubId)}/follow",
            gson.toJson(FollowClubPayload(userId = userId)),
            FollowClubResponse::class.java
        )

    suspend fun unfollowClub(clubId: String, userId: String): Result<FollowClubResponse> =
        request(
            "DELETE",
            "/v1/clubs/${encode(clubId)}/follow?user_id=${encode(userId)}",
            null,
            FollowClubResponse::class.java
        )

    private fun buildClubsPath(sport: String?): String =
        if (sport.isNullOrBlank()) "/v1/clubs" else "/v1/clubs?sport=${encode(sport)}"

    private fun encode(value: String): String =
        URLEncoder.encode(value, StandardCharsets.UTF_8.name())

    private suspend fun <T> request(
        method: String,
        path: String,
        jsonBody: String?,
        responseType: Class<T>
    ): Result<T> = withContext(Dispatchers.IO) {
        var connection: HttpURLConnection? = null
        try {
            val url = URL("$baseUrl$path")
            connection = (url.openConnection() as HttpURLConnection).apply {
                requestMethod = method
                connectTimeout = CONNECT_TIMEOUT_MS
                readTimeout = READ_TIMEOUT_MS
                setRequestProperty("Accept", "application/json")
                if (jsonBody != null) {
                    doOutput = true
                    setRequestProperty("Content-Type", "application/json; charset=UTF-8")
                }
            }

            if (jsonBody != null) {
                OutputStreamWriter(connection.outputStream, StandardCharsets.UTF_8).use { writer ->
                    writer.write(jsonBody)
                }
            }

            val code = connection.responseCode
            if (code !in 200..299) {
                return@withContext Result.failure(IllegalStateException("ZingSquad API returned HTTP $code for $path"))
            }

            val body = connection.inputStream.bufferedReader(StandardCharsets.UTF_8).use { reader ->
                val buffer = CharArray(8192)
                val builder = StringBuilder()
                var read: Int
                while (reader.read(buffer).also { read = it } != -1) {
                    if (builder.length + read > MAX_RESPONSE_BYTES) {
                        return@withContext Result.failure(IllegalStateException("API response exceeded 1 MiB limit"))
                    }
                    builder.append(buffer, 0, read)
                }
                builder.toString()
            }

            val parsed = gson.fromJson(body, responseType)
                ?: return@withContext Result.failure(IllegalStateException("Empty JSON response for $path"))
            Result.success(parsed)
        } catch (e: Exception) {
            Result.failure(e)
        } finally {
            connection?.disconnect()
        }
    }
}
