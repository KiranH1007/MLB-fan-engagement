"""Self-contained interactive web preview UI for ArenaClub.

Served at ``GET /app`` (and ``GET /`` when requested by a browser without
``user_id``) so founders and testers experience real fan-club cards, victory
stats, likes, follows, and posting instead of raw JSON payloads.
"""

from __future__ import annotations

ARENACLUB_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>ArenaClub — Cricket & Football Fan Clubs</title>
  <style>
    :root {
      --bg: #071326;
      --surface: #0f223f;
      --surface-2: #163056;
      --border: rgba(255, 255, 255, 0.09);
      --text: #f3f7fc;
      --muted: #93a7c2;
      --cyan: #00d1ff;
      --coral: #ff4f5a;
      --green: #22c55e;
      --radius: 16px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: radial-gradient(circle at top right, #102a52 0%, var(--bg) 52%);
      color: var(--text);
      min-height: 100vh;
    }
    header {
      position: sticky;
      top: 0;
      z-index: 20;
      backdrop-filter: blur(14px);
      background: rgba(7, 19, 38, 0.88);
      border-bottom: 1px solid var(--border);
    }
    .nav {
      max-width: 980px;
      margin: 0 auto;
      padding: 14px 18px;
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
      justify-content: space-between;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
      font-weight: 800;
      font-size: 1.2rem;
      letter-spacing: -0.02em;
    }
    .brand svg { width: 32px; height: 32px; }
    .controls { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    select, input, textarea, button {
      font: inherit;
      color: var(--text);
    }
    .user-select {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 7px 12px;
      font-size: 0.88rem;
    }
    .btn {
      border: 1px solid var(--border);
      background: var(--surface);
      border-radius: 999px;
      padding: 8px 14px;
      font-size: 0.88rem;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.08s ease, background 0.15s ease, border-color 0.15s ease;
    }
    .btn:hover { background: var(--surface-2); border-color: rgba(255,255,255,0.2); }
    .btn:active { transform: scale(0.97); }
    .btn-primary {
      background: linear-gradient(135deg, var(--coral), #ff6f59);
      border-color: transparent;
      color: #fff;
    }
    .btn-primary:hover { filter: brightness(1.06); }
    .btn-follow {
      background: rgba(0, 209, 255, 0.14);
      border-color: rgba(0, 209, 255, 0.5);
      color: var(--cyan);
    }
    .btn-following {
      background: rgba(34, 197, 94, 0.14);
      border-color: rgba(34, 197, 94, 0.45);
      color: var(--green);
    }
    main { max-width: 980px; margin: 0 auto; padding: 20px 18px 60px; }
    .banner {
      background: linear-gradient(135deg, rgba(0,209,255,0.12), rgba(255,79,90,0.12));
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 14px 18px;
      margin-bottom: 18px;
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      font-size: 0.9rem;
    }
    .banner span { color: var(--muted); }
    .tabs {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 16px;
    }
    .tab-group { display: flex; gap: 6px; flex-wrap: wrap; }
    .tab {
      border: 1px solid var(--border);
      background: transparent;
      color: var(--muted);
      padding: 8px 14px;
      border-radius: 999px;
      font-weight: 600;
      font-size: 0.9rem;
      cursor: pointer;
    }
    .tab.active {
      background: var(--text);
      color: var(--bg);
      border-color: var(--text);
    }
    .chip {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 0.82rem;
      font-weight: 600;
      cursor: pointer;
    }
    .chip.active {
      border-color: var(--cyan);
      color: var(--cyan);
      background: rgba(0, 209, 255, 0.12);
    }
    .grid { display: grid; gap: 14px; }
    .grid-clubs { grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .card-top {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
    }
    .pill {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 0.72rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }
    .pill-cricket { background: rgba(0, 209, 255, 0.16); color: var(--cyan); }
    .pill-football { background: rgba(255, 79, 90, 0.18); color: #ff7c85; }
    .pill-reason { background: rgba(255, 255, 255, 0.08); color: var(--muted); }
    .headline { margin: 0; font-size: 1.08rem; line-height: 1.38; font-weight: 700; }
    .meta { color: var(--muted); font-size: 0.82rem; }
    .stats-row {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(96px, 1fr));
      gap: 8px;
    }
    .stat-box {
      background: rgba(7, 19, 38, 0.55);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 9px 11px;
    }
    .stat-val { font-size: 1.05rem; font-weight: 800; color: var(--cyan); }
    .stat-key { font-size: 0.72rem; color: var(--muted); text-transform: uppercase; margin-top: 2px; }
    .actions {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding-top: 6px;
      border-top: 1px solid var(--border);
    }
    .actions-left { display: flex; gap: 8px; align-items: center; }
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(4, 10, 20, 0.75);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 18px;
      z-index: 50;
    }
    .modal-backdrop.open { display: flex; }
    .modal {
      width: 100%;
      max-width: 480px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .field label { display: block; font-size: 0.82rem; color: var(--muted); margin-bottom: 5px; }
    .field input, .field select, .field textarea {
      width: 100%;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 12px;
      font-size: 0.92rem;
    }
    .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    .toast {
      position: fixed;
      bottom: 20px;
      right: 20px;
      background: var(--surface-2);
      border: 1px solid var(--cyan);
      color: var(--text);
      padding: 10px 16px;
      border-radius: 12px;
      font-size: 0.88rem;
      display: none;
      z-index: 60;
    }
    .toast.show { display: block; }
    .empty { color: var(--muted); text-align: center; padding: 36px 16px; }
    a { color: var(--cyan); text-decoration: none; }
    a:hover { text-decoration: underline; }
  </style>
</head>
<body>
  <header>
    <div class="nav">
      <div class="brand">
        <svg viewBox="0 0 64 64" fill="none" aria-hidden="true">
          <rect width="64" height="64" rx="16" fill="#0B1F3A"/>
          <path d="M32 11L50 29L32 52L14 29Z" stroke="#00D1FF" stroke-width="3.5" stroke-linejoin="round"/>
          <path d="M16 32H24L28 22L33 41L38 26L41 32H48" stroke="#FF4F5A" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        <span>ArenaClub</span>
      </div>
      <div class="controls">
        <select id="userSelect" class="user-select" aria-label="Active fan profile">
          <option value="demo_user">Fan: demo_user</option>
          <option value="fan_cricket">Fan: fan_cricket</option>
          <option value="fan_football">Fan: fan_football</option>
        </select>
        <button class="btn btn-primary" id="openPostModal">+ Share Victory Stat</button>
      </div>
    </div>
  </header>

  <main>
    <div class="banner">
      <div>
        <strong>Interactive Local Preview</strong> ·
        <span>Showing seeded demo Cricket &amp; Football clubs (in-memory; resets on server restart).</span>
      </div>
      <a href="/docs" target="_blank" rel="noopener">API Docs →</a>
    </div>

    <div class="tabs">
      <div class="tab-group">
        <button class="tab active" data-tab="feed">Home Feed</button>
        <button class="tab" data-tab="clubs">Fan Clubs</button>
        <button class="tab" data-tab="saved">Saved (<span id="savedCount">0</span>)</button>
      </div>
      <div class="tab-group" id="sportFilters">
        <button class="chip active" data-sport="">All Sports</button>
        <button class="chip" data-sport="cricket">Cricket</button>
        <button class="chip" data-sport="football">Football</button>
      </div>
    </div>

    <section id="content"></section>
  </main>

  <div class="modal-backdrop" id="postModal" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
    <form class="modal" id="postForm">
      <h2 id="modalTitle" style="margin:0;font-size:1.15rem;">Share Victory Stat</h2>
      <div class="field">
        <label for="postClub">Fan Club</label>
        <select id="postClub" required></select>
      </div>
      <div class="field">
        <label for="postHeadline">Match moment headline</label>
        <textarea id="postHeadline" rows="2" minlength="3" maxlength="240" placeholder="e.g. Century off 58 balls seals a dramatic chase!" required></textarea>
      </div>
      <div class="two-col">
        <div class="field">
          <label for="statKey1">Stat label</label>
          <input id="statKey1" placeholder="runs" maxlength="40" />
        </div>
        <div class="field">
          <label for="statVal1">Value</label>
          <input id="statVal1" placeholder="102" maxlength="64" />
        </div>
      </div>
      <div class="two-col">
        <div class="field">
          <label for="statKey2">Second stat (optional)</label>
          <input id="statKey2" placeholder="strike_rate" maxlength="40" />
        </div>
        <div class="field">
          <label for="statVal2">Value</label>
          <input id="statVal2" placeholder="175.8" maxlength="64" />
        </div>
      </div>
      <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:4px;">
        <button type="button" class="btn" id="closePostModal">Cancel</button>
        <button type="submit" class="btn btn-primary">Publish Post</button>
      </div>
    </form>
  </div>

  <div class="toast" id="toast"></div>

  <script>
    const state = {
      userId: "demo_user",
      tab: "feed",
      sport: "",
      clubs: [],
      feedItems: [],
      followedIds: new Set(),
      saved: new Map(),
    };

    const $ = (id) => document.getElementById(id);

    function esc(value) {
      return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    function showToast(msg) {
      const el = $("toast");
      el.textContent = msg;
      el.classList.add("show");
      setTimeout(() => el.classList.remove("show"), 2400);
    }

    function clubName(clubId) {
      const found = state.clubs.find((c) => c.club_id === clubId);
      return found ? found.name : clubId;
    }

    async function api(path, options) {
      const res = await fetch(path, {
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        ...options,
      });
      if (!res.ok) {
        const errText = await res.text();
        throw new Error(`HTTP ${res.status}: ${errText}`);
      }
      return res.json();
    }

    async function loadAll() {
      try {
        const [clubData, feedData] = await Promise.all([
          api("/v1/clubs"),
          api(`/v1/feed?user_id=${encodeURIComponent(state.userId)}&limit=30`),
        ]);
        state.clubs = clubData.clubs;
        state.feedItems = feedData.items;
        state.followedIds = new Set(feedData.followed_club_ids);
        renderClubOptions();
        render();
      } catch (err) {
        $("content").innerHTML = `<div class="card empty">Could not reach ArenaClub API: ${esc(err.message)}</div>`;
      }
    }

    function renderClubOptions() {
      $("postClub").innerHTML = state.clubs
        .map((c) => `<option value="${esc(c.club_id)}">${esc(c.name)} (${esc(c.sport)})</option>`)
        .join("");
    }

    function renderPostCard(post, reasonLabel) {
      const isSaved = state.saved.has(post.post_id);
      const statsEntries = Object.entries(post.stats || {}).slice(0, 6);
      const statsHtml = statsEntries.length
        ? `<div class="stats-row">${statsEntries
            .map(([k, v]) => `<div class="stat-box"><div class="stat-val">${esc(v)}</div><div class="stat-key">${esc(k.replace(/_/g, " "))}</div></div>`)
            .join("")}</div>`
        : "";
      const sportClass = post.sport === "cricket" ? "pill-cricket" : "pill-football";
      return `
        <article class="card">
          <div class="card-top">
            <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
              <span class="pill ${sportClass}">${esc(post.sport)}</span>
              <span class="meta">${esc(clubName(post.club_id))}</span>
            </div>
            <span class="pill pill-reason">${esc(reasonLabel)}</span>
          </div>
          <h3 class="headline">${esc(post.headline)}</h3>
          ${statsHtml}
          <div class="actions">
            <div class="actions-left">
              <button class="btn" data-like="${esc(post.post_id)}">♥ ${esc(post.likes)}</button>
              <button class="btn" data-share="${esc(post.headline)}">Share</button>
            </div>
            <button class="btn" data-save="${esc(post.post_id)}">${isSaved ? "★ Saved" : "☆ Save"}</button>
          </div>
        </article>`;
    }

    function render() {
      $("savedCount").textContent = state.saved.size;
      const root = $("content");

      if (state.tab === "feed") {
        const items = state.sport
          ? state.feedItems.filter((item) => item.post.sport === state.sport)
          : state.feedItems;
        if (!items.length) {
          root.innerHTML = `<div class="card empty">No posts for this filter yet. Share the first victory stat!</div>`;
          return;
        }
        root.innerHTML = `<div class="grid">${items
          .map((item) => renderPostCard(item.post, item.reason.replace(/_/g, " ")))
          .join("")}</div>`;
      } else if (state.tab === "clubs") {
        const clubs = state.sport
          ? state.clubs.filter((c) => c.sport === state.sport)
          : state.clubs;
        root.innerHTML = `<div class="grid grid-clubs">${clubs
          .map((c) => {
            const following = state.followedIds.has(c.club_id);
            const sportClass = c.sport === "cricket" ? "pill-cricket" : "pill-football";
            return `
              <article class="card">
                <div class="card-top">
                  <div>
                    <span class="pill ${sportClass}">${esc(c.sport)}</span>
                    <h3 class="headline" style="margin-top:8px;">${esc(c.name)}</h3>
                    <div class="meta">${esc(c.city)}</div>
                  </div>
                  <button class="btn ${following ? "btn-following" : "btn-follow"}" data-follow="${esc(c.club_id)}">
                    ${following ? "✓ Following" : "+ Follow"}
                  </button>
                </div>
                <div class="meta">${esc(c.tagline)}</div>
                <div class="meta" style="margin-top:auto;">${esc(c.follower_count)} followers · ${esc(c.post_count)} victory posts</div>
              </article>`;
          })
          .join("")}</div>`;
      } else {
        const saved = Array.from(state.saved.values());
        root.innerHTML = saved.length
          ? `<div class="grid">${saved.map((p) => renderPostCard(p, "saved")).join("")}</div>`
          : `<div class="card empty">Save victory-stat posts from your Home Feed to view them here.</div>`;
      }
    }

    document.addEventListener("click", async (event) => {
      const tabBtn = event.target.closest("[data-tab]");
      if (tabBtn) {
        document.querySelectorAll("[data-tab]").forEach((el) => el.classList.remove("active"));
        tabBtn.classList.add("active");
        state.tab = tabBtn.dataset.tab;
        render();
        return;
      }

      const sportBtn = event.target.closest("[data-sport]");
      if (sportBtn) {
        document.querySelectorAll("[data-sport]").forEach((el) => el.classList.remove("active"));
        sportBtn.classList.add("active");
        state.sport = sportBtn.dataset.sport;
        render();
        return;
      }

      const likeBtn = event.target.closest("[data-like]");
      if (likeBtn) {
        const postId = likeBtn.dataset.like;
        try {
          const updated = await api(`/v1/posts/${encodeURIComponent(postId)}/like`, { method: "POST", body: "{}" });
          state.feedItems = state.feedItems.map((it) =>
            it.post.post_id === postId ? { ...it, post: { ...it.post, likes: updated.likes } } : it
          );
          if (state.saved.has(postId)) {
            state.saved.set(postId, { ...state.saved.get(postId), likes: updated.likes });
          }
          render();
        } catch (err) {
          showToast("Like failed: " + err.message);
        }
        return;
      }

      const saveBtn = event.target.closest("[data-save]");
      if (saveBtn) {
        const postId = saveBtn.dataset.save;
        if (state.saved.has(postId)) {
          state.saved.delete(postId);
          showToast("Removed from Saved");
        } else {
          const found = state.feedItems.find((it) => it.post.post_id === postId);
          if (found) state.saved.set(postId, found.post);
          showToast("Saved victory stat");
        }
        render();
        return;
      }

      const shareBtn = event.target.closest("[data-share]");
      if (shareBtn) {
        try {
          await navigator.clipboard.writeText(`ArenaClub — ${shareBtn.dataset.share}`);
          showToast("Copied post link text!");
        } catch {
          showToast("Share ready: " + shareBtn.dataset.share);
        }
        return;
      }

      const followBtn = event.target.closest("[data-follow]");
      if (followBtn) {
        const clubId = followBtn.dataset.follow;
        try {
          const res = await api(`/v1/clubs/${encodeURIComponent(clubId)}/follow`, {
            method: "POST",
            body: JSON.stringify({ user_id: state.userId }),
          });
          state.followedIds = new Set(res.followed_club_ids);
          state.clubs = state.clubs.map((c) =>
            c.club_id === res.club_id ? { ...c, follower_count: res.follower_count } : c
          );
          showToast(res.already_following ? "Already following club" : `Following ${clubName(clubId)}!`);
          const feedData = await api(`/v1/feed?user_id=${encodeURIComponent(state.userId)}&limit=30`);
          state.feedItems = feedData.items;
          render();
        } catch (err) {
          showToast("Follow failed: " + err.message);
        }
      }
    });

    $("userSelect").addEventListener("change", (e) => {
      state.userId = e.target.value;
      loadAll();
    });

    $("openPostModal").addEventListener("click", () => $("postModal").classList.add("open"));
    $("closePostModal").addEventListener("click", () => $("postModal").classList.remove("open"));
    $("postModal").addEventListener("click", (e) => {
      if (e.target === $("postModal")) $("postModal").classList.remove("open");
    });

    $("postForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const clubId = $("postClub").value;
      const club = state.clubs.find((c) => c.club_id === clubId);
      if (!club) return;

      const stats = {};
      for (const [kId, vId] of [["statKey1", "statVal1"], ["statKey2", "statVal2"]]) {
        const k = $(kId).value.trim();
        const rawV = $(vId).value.trim();
        if (k && rawV) {
          const num = Number(rawV);
          stats[k] = Number.isFinite(num) && rawV !== "" ? num : rawV;
        }
      }

      try {
        await api("/v1/posts", {
          method: "POST",
          body: JSON.stringify({
            author_id: state.userId,
            club_id: club.club_id,
            sport: club.sport,
            headline: $("postHeadline").value.trim(),
            stats,
            tags: [club.sport, club.club_id],
          }),
        });
        $("postForm").reset();
        $("postModal").classList.remove("open");
        state.tab = "feed";
        document.querySelectorAll("[data-tab]").forEach((el) => el.classList.toggle("active", el.dataset.tab === "feed"));
        showToast("Victory stat published!");
        await loadAll();
      } catch (err) {
        showToast("Could not post: " + err.message);
      }
    });

    loadAll();
  </script>
</body>
</html>
"""
