package com.arenaclub.app.ui

import android.content.Intent
import android.widget.Toast
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AccountCircle
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.AssistChip
import androidx.compose.material3.BottomAppBar
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.navigation.NavController
import com.arenaclub.app.R
import com.arenaclub.app.data.ArenaClubApiClient
import com.arenaclub.app.data.ClubSummary
import com.arenaclub.app.data.CreatePostPayload
import com.arenaclub.app.data.FeedItemDto
import com.arenaclub.app.data.PostDto
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.firestore.FirebaseFirestore
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await
import kotlinx.coroutines.withContext

/** Session-scoped saved victory-stat posts for quick viewing in Favorites. */
private object SavedPostsHolder {
    val posts = mutableStateListOf<PostDto>()

    fun toggle(post: PostDto): Boolean {
        val index = posts.indexOfFirst { it.postId == post.postId }
        return if (index >= 0) {
            posts.removeAt(index)
            false
        } else {
            posts.add(0, post)
            true
        }
    }

    fun isSaved(postId: String): Boolean = posts.any { it.postId == postId }
}

@Composable
fun MainScreen(navController: NavController) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val auth = remember { FirebaseAuth.getInstance() }
    val currentUser = auth.currentUser
    val db = remember { FirebaseFirestore.getInstance() }

    var username by remember { mutableStateOf("") }
    var feedItems by remember { mutableStateOf(emptyList<FeedItemDto>()) }
    var clubs by remember { mutableStateOf(emptyList<ClubSummary>()) }
    var feedSource by remember { mutableStateOf("popular_fallback") }
    var isLoading by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf<String?>(null) }
    var showAddPostDialog by remember { mutableStateOf(false) }

    val userId = currentUser?.uid.orEmpty()

    suspend fun refreshFeed() {
        if (userId.isBlank()) {
            error = "Please sign in to view your ArenaClub feed."
            isLoading = false
            return
        }
        error = null
        val feedResult = ArenaClubApiClient.getFeed(userId = userId, limit = 20)
        val clubsResult = ArenaClubApiClient.getClubs()
        feedResult.onSuccess { response ->
            feedItems = response.items
            feedSource = response.source
        }.onFailure { err ->
            error = err.message ?: "Could not load ArenaClub feed."
        }
        clubsResult.onSuccess { response ->
            clubs = response.clubs
        }
        isLoading = false
    }

    LaunchedEffect(userId) {
        if (userId.isNotBlank()) {
            try {
                val doc = db.collection("users").document(userId).get().await()
                if (doc.exists()) {
                    username = doc.getString("username").orEmpty()
                }
            } catch (_: Exception) {
                // Profile lookup is non-fatal; feed still loads with Firebase UID.
            }
        }
        refreshFeed()
    }

    Scaffold(
        topBar = { HomeAppBar(navController = navController, username = username.ifBlank { userId }) },
        bottomBar = {
            BottomNavigationBar(
                navController = navController,
                onAddPostClick = { showAddPostDialog = true }
            )
        }
    ) { paddingValues ->
        LazyColumn(
            modifier = Modifier
                .padding(paddingValues)
                .fillMaxSize()
        ) {
            item {
                Column(modifier = Modifier.padding(16.dp)) {
                    Text(
                        text = if (feedSource == "personalized") "Your ArenaClub Feed" else "Trending Match Moments",
                        style = MaterialTheme.typography.headlineSmall,
                        fontWeight = FontWeight.Bold
                    )
                    Text(
                        text = "Follow Cricket & Football clubs to personalize this feed.",
                        style = MaterialTheme.typography.bodySmall,
                        color = Color.Gray
                    )
                }
            }

            if (isLoading) {
                item {
                    Box(modifier = Modifier.fillMaxWidth().padding(24.dp), contentAlignment = Alignment.Center) {
                        CircularProgressIndicator()
                    }
                }
            } else if (error != null) {
                item {
                    Column(modifier = Modifier.padding(16.dp)) {
                        Text(text = error.orEmpty(), color = MaterialTheme.colorScheme.error)
                        Spacer(modifier = Modifier.height(8.dp))
                        Button(onClick = {
                            isLoading = true
                            scope.launch { refreshFeed() }
                        }) {
                            Text("Retry")
                        }
                    }
                }
            } else if (feedItems.isEmpty()) {
                item {
                    Text(text = "No posts yet. Share the first victory stat!", modifier = Modifier.padding(16.dp))
                }
            } else {
                items(feedItems, key = { it.post.postId }) { item ->
                    PostCard(
                        post = item.post,
                        badge = item.reason.replace('_', ' '),
                        onLike = {
                            scope.launch {
                                ArenaClubApiClient.likePost(item.post.postId)
                                    .onSuccess { updated ->
                                        feedItems = feedItems.map { current ->
                                            if (current.post.postId == updated.postId) {
                                                current.copy(post = current.post.copy(likes = updated.likes))
                                            } else {
                                                current
                                            }
                                        }
                                    }
                                    .onFailure { err ->
                                        Toast.makeText(context, "Like failed: ${err.message}", Toast.LENGTH_SHORT).show()
                                    }
                            }
                        }
                    )
                }
            }
        }
    }

    if (showAddPostDialog) {
        AddPostDialog(
            clubs = clubs,
            onDismissRequest = { showAddPostDialog = false },
            onSubmit = { club, headline, statKey, statValue ->
                scope.launch {
                    val stats = if (statKey.isNotBlank() && statValue.isNotBlank()) {
                        val parsed: Any = statValue.toDoubleOrNull() ?: statValue
                        mapOf(statKey.trim() to parsed)
                    } else {
                        emptyMap()
                    }
                    val payload = CreatePostPayload(
                        authorId = userId.ifBlank { "anonymous_fan" },
                        clubId = club.clubId,
                        sport = club.sport,
                        headline = headline.trim(),
                        stats = stats,
                        tags = listOf(club.sport, club.clubId)
                    )
                    ArenaClubApiClient.createPost(payload)
                        .onSuccess {
                            showAddPostDialog = false
                            Toast.makeText(context, "Victory stat posted!", Toast.LENGTH_SHORT).show()
                            refreshFeed()
                        }
                        .onFailure { err ->
                            Toast.makeText(context, "Post failed: ${err.message}", Toast.LENGTH_SHORT).show()
                        }
                }
            }
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HomeAppBar(navController: NavController, username: String) {
    val context = LocalContext.current
    val auth = remember { FirebaseAuth.getInstance() }
    val coroutineScope = rememberCoroutineScope()
    var showMenu by remember { mutableStateOf(false) }
    var showProfile by remember { mutableStateOf(false) }

    TopAppBar(
        title = {
            Text(
                text = "ArenaClub",
                fontWeight = FontWeight.Bold
            )
        },
        actions = {
            IconButton(onClick = { showMenu = true }) {
                Icon(Icons.Filled.AccountCircle, contentDescription = "Profile Menu")
            }

            DropdownMenu(
                expanded = showMenu,
                onDismissRequest = { showMenu = false }
            ) {
                DropdownMenuItem(text = { Text("Profile") }, onClick = {
                    showProfile = true
                    showMenu = false
                })
                DropdownMenuItem(
                    text = { Text("Logout") },
                    onClick = {
                        coroutineScope.launch {
                            try {
                                withContext(Dispatchers.IO) { auth.signOut() }
                                Toast.makeText(context, "Logout Successful!", Toast.LENGTH_SHORT).show()
                                navController.navigate("login_screen") {
                                    popUpTo("main_screen") { inclusive = true }
                                }
                            } catch (e: Exception) {
                                Toast.makeText(context, "Logout Failed: ${e.message}", Toast.LENGTH_SHORT).show()
                            }
                        }
                        showMenu = false
                    }
                )
            }
        }
    )

    if (showProfile) {
        AlertDialog(
            onDismissRequest = { showProfile = false },
            title = { Text("Profile") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Icon(
                        painter = painterResource(id = R.drawable.person),
                        contentDescription = "Profile Image",
                        modifier = Modifier.size(64.dp).clip(CircleShape)
                    )
                    Text("Fan: ${username.ifBlank { "Guest" }}")
                    Text("Saved Posts: ${SavedPostsHolder.posts.size}")
                }
            },
            confirmButton = {
                Button(onClick = { showProfile = false }) { Text("Close") }
            }
        )
    }
}

@Composable
fun BottomNavigationBar(navController: NavController, onAddPostClick: () -> Unit) {
    BottomAppBar {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceEvenly
        ) {
            IconButton(onClick = {
                navController.navigate("main_screen") {
                    launchSingleTop = true
                }
            }) {
                Icon(
                    painter = painterResource(R.drawable.home),
                    contentDescription = "Feed",
                    modifier = Modifier.size(25.dp)
                )
            }
            IconButton(onClick = {
                navController.navigate("clubs_screen") {
                    launchSingleTop = true
                }
            }) {
                Icon(
                    painter = painterResource(R.drawable.search),
                    contentDescription = "Clubs",
                    modifier = Modifier.size(25.dp)
                )
            }
            IconButton(onClick = onAddPostClick) {
                Icon(
                    painter = painterResource(R.drawable.add_post),
                    contentDescription = "Share Victory Stat",
                    modifier = Modifier.size(25.dp)
                )
            }
            IconButton(onClick = {
                navController.navigate("favorites_screen") {
                    launchSingleTop = true
                }
            }) {
                Icon(
                    painter = painterResource(R.drawable.heart),
                    contentDescription = "Saved Posts",
                    modifier = Modifier.size(26.dp)
                )
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ClubsScreen(navController: NavController) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val userId = remember { FirebaseAuth.getInstance().currentUser?.uid.orEmpty() }

    var selectedSport by remember { mutableStateOf<String?>(null) }
    var clubs by remember { mutableStateOf(emptyList<ClubSummary>()) }
    var followedIds by remember { mutableStateOf(emptySet<String>()) }
    var isLoading by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(selectedSport) {
        isLoading = true
        error = null
        ArenaClubApiClient.getClubs(sport = selectedSport)
            .onSuccess { response -> clubs = response.clubs }
            .onFailure { err -> error = err.message ?: "Failed to load clubs." }
        if (userId.isNotBlank()) {
            ArenaClubApiClient.getFeed(userId = userId, limit = 1)
                .onSuccess { response -> followedIds = response.followedClubIds.toSet() }
        }
        isLoading = false
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Fan Clubs", fontWeight = FontWeight.Bold) }
            )
        },
        bottomBar = {
            BottomNavigationBar(
                navController = navController,
                onAddPostClick = { navController.navigate("main_screen") }
            )
        }
    ) { paddingValues ->
        Column(
            modifier = Modifier
                .padding(paddingValues)
                .fillMaxSize()
                .padding(horizontal = 16.dp)
        ) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.padding(vertical = 8.dp)) {
                FilterChip(
                    selected = selectedSport == null,
                    onClick = { selectedSport = null },
                    label = { Text("All") }
                )
                FilterChip(
                    selected = selectedSport == "cricket",
                    onClick = { selectedSport = "cricket" },
                    label = { Text("Cricket") }
                )
                FilterChip(
                    selected = selectedSport == "football",
                    onClick = { selectedSport = "football" },
                    label = { Text("Football") }
                )
            }

            if (isLoading) {
                Box(modifier = Modifier.fillMaxWidth().padding(24.dp), contentAlignment = Alignment.Center) {
                    CircularProgressIndicator()
                }
            } else if (error != null) {
                Text(error.orEmpty(), color = MaterialTheme.colorScheme.error)
            } else {
                LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    items(clubs, key = { it.clubId }) { club ->
                        val isFollowing = club.clubId in followedIds
                        Card(modifier = Modifier.fillMaxWidth()) {
                            Column(modifier = Modifier.padding(16.dp)) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.SpaceBetween,
                                    verticalAlignment = Alignment.CenterVertically
                                ) {
                                    Column(modifier = Modifier.weight(1f)) {
                                        Text(club.name, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                                        Text("${club.sport.uppercase()} · ${club.city}", style = MaterialTheme.typography.labelSmall, color = Color.Gray)
                                    }
                                    if (isFollowing) {
                                        OutlinedButton(onClick = {
                                            if (userId.isBlank()) return@OutlinedButton
                                            scope.launch {
                                                ArenaClubApiClient.unfollowClub(club.clubId, userId)
                                                    .onSuccess { res ->
                                                        followedIds = res.followedClubIds.toSet()
                                                        clubs = clubs.map { existing ->
                                                            if (existing.clubId == res.clubId) {
                                                                existing.copy(followerCount = res.followerCount)
                                                            } else {
                                                                existing
                                                            }
                                                        }
                                                        Toast.makeText(context, "Unfollowed ${club.name}", Toast.LENGTH_SHORT).show()
                                                    }
                                                    .onFailure { err ->
                                                        Toast.makeText(context, "Unfollow failed: ${err.message}", Toast.LENGTH_SHORT).show()
                                                    }
                                            }
                                        }) { Text("Following") }
                                    } else {
                                        Button(onClick = {
                                            if (userId.isBlank()) {
                                                Toast.makeText(context, "Sign in to follow clubs.", Toast.LENGTH_SHORT).show()
                                                return@Button
                                            }
                                            scope.launch {
                                                ArenaClubApiClient.followClub(club.clubId, userId)
                                                    .onSuccess { res ->
                                                        followedIds = res.followedClubIds.toSet()
                                                        clubs = clubs.map { existing ->
                                                            if (existing.clubId == res.clubId) {
                                                                existing.copy(followerCount = res.followerCount)
                                                            } else {
                                                                existing
                                                            }
                                                        }
                                                        Toast.makeText(context, "Following ${club.name}", Toast.LENGTH_SHORT).show()
                                                    }
                                                    .onFailure { err ->
                                                        Toast.makeText(context, "Follow failed: ${err.message}", Toast.LENGTH_SHORT).show()
                                                    }
                                            }
                                        }) {
                                            Text("Follow")
                                        }
                                    }
                                }
                                Spacer(modifier = Modifier.height(6.dp))
                                Text(club.tagline, style = MaterialTheme.typography.bodyMedium)
                                Spacer(modifier = Modifier.height(6.dp))
                                Text(
                                    "${club.followerCount} followers · ${club.postCount} victory posts",
                                    style = MaterialTheme.typography.labelMedium,
                                    color = Color.Gray
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun FavoritesScreen() {
    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        item {
            Text("Saved Victory Stats", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
        }
        if (SavedPostsHolder.posts.isEmpty()) {
            item {
                Text("Tap the bookmark icon on any feed post to save it here.", color = Color.Gray)
            }
        } else {
            items(SavedPostsHolder.posts, key = { it.postId }) { post ->
                PostCard(post = post, badge = "saved", onLike = {})
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun AddPostDialog(
    clubs: List<ClubSummary>,
    onDismissRequest: () -> Unit,
    onSubmit: (ClubSummary, String, String, String) -> Unit
) {
    val defaultClub = clubs.firstOrNull()
    var selectedClub by remember(clubs) { mutableStateOf(defaultClub) }
    var headline by remember { mutableStateOf("") }
    var statKey by remember { mutableStateOf("") }
    var statValue by remember { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismissRequest,
        title = { Text("Share Victory Stat") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                if (clubs.isEmpty()) {
                    Text("Clubs are still loading. Please retry in a moment.", color = Color.Gray)
                } else {
                    Text("Club", style = MaterialTheme.typography.labelMedium)
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        clubs.take(4).forEach { club ->
                            FilterChip(
                                selected = selectedClub?.clubId == club.clubId,
                                onClick = { selectedClub = club },
                                label = { Text(club.name.removeSuffix(" Club")) }
                            )
                        }
                    }
                }
                OutlinedTextField(
                    value = headline,
                    onValueChange = { headline = it },
                    label = { Text("Match moment headline") },
                    modifier = Modifier.fillMaxWidth()
                )
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = statKey,
                        onValueChange = { statKey = it },
                        label = { Text("Stat (e.g. runs)") },
                        modifier = Modifier.weight(1f)
                    )
                    OutlinedTextField(
                        value = statValue,
                        onValueChange = { statValue = it },
                        label = { Text("Value") },
                        modifier = Modifier.weight(1f)
                    )
                }
            }
        },
        confirmButton = {
            Button(
                enabled = selectedClub != null && headline.trim().length >= 3,
                onClick = {
                    val club = selectedClub ?: return@Button
                    onSubmit(club, headline, statKey, statValue)
                }
            ) {
                Text("Post")
            }
        },
        dismissButton = {
            OutlinedButton(onClick = onDismissRequest) { Text("Cancel") }
        }
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun PostCard(post: PostDto, badge: String, onLike: () -> Unit) {
    val context = LocalContext.current
    var isSaved by remember(post.postId) { mutableStateOf(SavedPostsHolder.isSaved(post.postId)) }

    Card(
        modifier = Modifier
            .padding(horizontal = 12.dp, vertical = 6.dp)
            .fillMaxWidth()
    ) {
        Column(modifier = Modifier.padding(16.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "${post.sport.uppercase()} · ${post.clubId}",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.primary
                )
                Text(
                    text = badge,
                    style = MaterialTheme.typography.labelSmall,
                    color = Color.Gray
                )
            }
            Spacer(modifier = Modifier.height(6.dp))
            Text(
                text = post.headline,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold
            )

            if (post.stats.isNotEmpty()) {
                Spacer(modifier = Modifier.height(8.dp))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    post.stats.entries.take(6).forEach { (key, value) ->
                        AssistChip(
                            onClick = {},
                            label = { Text("$key: $value") }
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(8.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    IconButton(onClick = onLike) {
                        Icon(
                            painter = painterResource(R.drawable.like),
                            contentDescription = "Like Post",
                            modifier = Modifier.size(20.dp)
                        )
                    }
                    Text("${post.likes}", style = MaterialTheme.typography.labelMedium)

                    IconButton(onClick = {
                        val shareIntent = Intent(Intent.ACTION_SEND).apply {
                            type = "text/plain"
                            putExtra(Intent.EXTRA_TEXT, "ArenaClub · ${post.headline}")
                        }
                        context.startActivity(Intent.createChooser(shareIntent, "Share Victory Stat"))
                    }) {
                        Icon(
                            painter = painterResource(R.drawable.share),
                            contentDescription = "Share Post",
                            modifier = Modifier.size(20.dp)
                        )
                    }
                }

                IconButton(onClick = {
                    isSaved = SavedPostsHolder.toggle(post)
                    val msg = if (isSaved) "Saved" else "Removed from saved"
                    Toast.makeText(context, msg, Toast.LENGTH_SHORT).show()
                }) {
                    Icon(
                        painter = painterResource(if (isSaved) R.drawable.save_icon_filled else R.drawable.save_icon),
                        contentDescription = "Save Post",
                        modifier = Modifier.size(20.dp),
                        tint = if (isSaved) Color.Red else Color.Black
                    )
                }
            }
        }
    }
}
