"""Self-contained interactive web preview UI for ZingSquad.

Demonstrates the full daily fan habit loop (Match-Day Polls -> Victory-Stat
& Media Posts -> Debate Comments -> Fan Leaderboard) with automatic sport
filtering per active fan profile.
"""

from __future__ import annotations

ZINGSQUAD_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>ZingSquad — Match-Day Fan Clubs, Polls & Victory Stats</title>
  <style>
    :root {
      --bg: #faf9f6;
      --surface: #ffffff;
      --surface-2: #f4f1ea;
      --border: #e8e2d5;
      --text: #141413;
      --muted: #6b655b;
      --cyan: #9a7209;
      --coral: #141413;
      --gold: #b8860b;
      --gold-bright: #c9971f;
      --gold-soft: #fbf5e6;
      --green: #166534;
      --live: #b91c1c;
      --radius: 18px;
      --shadow: 0 1px 2px rgba(20, 20, 19, 0.04), 0 8px 24px rgba(20, 20, 19, 0.05);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: radial-gradient(circle at top right, #f5eedc 0%, var(--bg) 42%);
      color: var(--text);
      min-height: 100vh;
    }
    header {
      position: sticky;
      top: 0;
      z-index: 20;
      backdrop-filter: blur(16px);
      background: rgba(250, 249, 246, 0.9);
      border-bottom: 1px solid var(--border);
    }
    .nav {
      max-width: 980px;
      margin: 0 auto;
      padding: 12px 18px;
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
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
    select, input, textarea, button { font: inherit; color: var(--text); }
    .user-select {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 7px 12px;
      font-size: 0.86rem;
    }
    .btn {
      border: 1px solid var(--border);
      background: var(--surface);
      border-radius: 999px;
      padding: 7px 13px;
      font-size: 0.85rem;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.08s ease, background 0.15s ease, border-color 0.15s ease;
    }
    .btn:hover { background: var(--surface-2); border-color: rgba(255,255,255,0.22); }
    .btn:active { transform: scale(0.97); }
    .btn-primary {
      background: linear-gradient(135deg, #1b1a18, #2d2a23);
      border: 1px solid #c9971f;
      color: #fbf5e6;
    }
    .btn-primary:hover { background: #c9971f; color: #141413; border-color: #c9971f; }
    .btn-follow {
      background: var(--gold-soft);
      border-color: rgba(184, 134, 11, 0.55);
      color: var(--gold);
    }
    .btn-following {
      background: #ecfdf5;
      border-color: rgba(22, 101, 52, 0.35);
      color: var(--green);
    }
    main { max-width: 980px; margin: 0 auto; padding: 18px 18px 70px; }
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
      font-size: 0.88rem;
      cursor: pointer;
    }
    .tab.active { background: var(--text); color: var(--bg); border-color: var(--text); }
    .chip {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 0.8rem;
      font-weight: 600;
      cursor: pointer;
    }
    .chip.active {
      border-color: var(--gold-bright);
      color: var(--gold);
      background: var(--gold-soft);
    }
    .grid { display: grid; gap: 14px; }
    .grid-clubs { grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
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
      gap: 4px;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 0.7rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }
    .pill-cricket { background: #fbf5e6; color: #8c6506; border: 1px solid rgba(184,134,11,0.28); }
    .pill-football { background: #fef2f2; color: var(--live); border: 1px solid rgba(185,28,28,0.22); }
    .pill-reason { background: var(--surface-2); color: var(--muted); }
    .pill-gold { background: linear-gradient(135deg, #fbf5e6, #f4e6bf); color: #7c5805; border: 1px solid rgba(184,134,11,0.35); }
    .headline { margin: 0; font-size: 1.08rem; line-height: 1.38; font-weight: 700; }
    .meta { color: var(--muted); font-size: 0.82rem; }
    .media-frame {
      position: relative;
      border-radius: 14px;
      overflow: hidden;
      min-height: 168px;
      border: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      justify-content: flex-end;
      padding: 14px;
      background-size: cover;
      background-position: center;
    }
    .media-cricket {
      background:
        radial-gradient(circle at 82% 20%, rgba(201, 151, 31, 0.42), transparent 55%),
        linear-gradient(135deg, #17211c 0%, #0f1713 55%, #1d2621 100%);
    }
    .media-football {
      background:
        radial-gradient(circle at 82% 20%, rgba(201, 151, 31, 0.36), transparent 55%),
        linear-gradient(135deg, #1d1b18 0%, #141413 55%, #2b2419 100%);
    }
    .media-frame img {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      object-fit: cover;
    }
    .media-overlay {
      position: relative;
      z-index: 2;
      background: linear-gradient(180deg, transparent, rgba(20, 20, 19, 0.86));
      margin: -14px;
      padding: 36px 14px 12px;
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: 10px;
    }
    .media-badge {
      background: rgba(255, 255, 255, 0.16);
      backdrop-filter: blur(8px);
      border: 1px solid rgba(255, 255, 255, 0.3);
      color: #fff;
      border-radius: 999px;
      padding: 4px 10px;
      font-size: 0.72rem;
      font-weight: 700;
      white-space: nowrap;
    }
    .play-center {
      position: absolute;
      top: 50%;
      left: 50%;
      transform: translate(-50%, -60%);
      width: 50px;
      height: 50px;
      border-radius: 50%;
      background: linear-gradient(135deg, #d4a62a, #a67809);
      color: #141413;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 1.15rem;
      box-shadow: 0 10px 26px rgba(0, 0, 0, 0.35);
      z-index: 2;
    }
    .stats-row {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(96px, 1fr));
      gap: 8px;
    }
    .stat-box {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 12px;
    }
    .stat-val { font-size: 1.08rem; font-weight: 800; color: var(--text); }
    .stat-key { font-size: 0.68rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; margin-top: 2px; }
    .actions {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding-top: 6px;
      border-top: 1px solid var(--border);
      flex-wrap: wrap;
    }
    .actions-left { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
    .comments-box {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .comment-row { font-size: 0.86rem; line-height: 1.35; }
    .comment-row strong { color: var(--text); }
    .comment-form { display: flex; gap: 8px; margin-top: 4px; }
    .comment-form input {
      flex: 1;
      background: #fff;
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 7px 12px;
      font-size: 0.85rem;
    }
    .poll-option {
      position: relative;
      width: 100%;
      text-align: left;
      border: 1px solid var(--border);
      background: var(--bg);
      border-radius: 12px;
      padding: 10px 12px;
      overflow: hidden;
      cursor: pointer;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 0.9rem;
      font-weight: 600;
    }
    .poll-option.selected { border-color: var(--gold-bright); }
    .poll-bar {
      position: absolute;
      inset: 0 auto 0 0;
      background: linear-gradient(90deg, rgba(201, 151, 31, 0.24), rgba(201, 151, 31, 0.12));
      z-index: 0;
      pointer-events: none;
    }
    .poll-option span { position: relative; z-index: 1; }
    .lb-row {
      display: grid;
      grid-template-columns: 44px 1fr auto auto;
      gap: 12px;
      align-items: center;
      padding: 12px 14px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 12px;
    }
    .lb-rank { font-size: 1.15rem; font-weight: 800; color: var(--gold); text-align: center; }
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(20, 20, 19, 0.45);
      backdrop-filter: blur(4px);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 18px;
      z-index: 50;
    }
    .modal-backdrop.open { display: flex; }
    .modal {
      width: 100%;
      max-width: 500px;
      max-height: 92vh;
      overflow-y: auto;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px;
      display: flex;
      flex-direction: column;
      gap: 11px;
    }
    .field label { display: block; font-size: 0.8rem; color: var(--muted); margin-bottom: 4px; }
    .field input, .field select, .field textarea {
      width: 100%;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 9px 11px;
      font-size: 0.9rem;
    }
    .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    .toast {
      position: fixed;
      bottom: 20px;
      right: 20px;
      background: var(--text);
      border: 1px solid var(--gold-bright);
      color: var(--gold-soft);
      padding: 10px 16px;
      border-radius: 12px;
      font-size: 0.86rem;
      box-shadow: var(--shadow);
      display: none;
      z-index: 60;
    }
    .toast.show { display: block; }
    .empty { color: var(--muted); text-align: center; padding: 34px 16px; }
    a { color: var(--cyan); text-decoration: none; }
    .avatar-btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 38px;
      height: 38px;
      border-radius: 50%;
      border: 2px solid var(--gold-bright);
      background: #141413;
      color: #faf9f6;
      font-weight: 800;
      font-size: 0.85rem;
      cursor: pointer;
      transition: transform 0.12s ease, box-shadow 0.15s ease;
    }
    .avatar-btn:hover { transform: scale(1.05); box-shadow: 0 4px 12px rgba(201,151,31,0.3); }
    .avatar-lg {
      width: 60px;
      height: 60px;
      border-radius: 50%;
      border: 2.5px solid var(--gold-bright);
      background: linear-gradient(135deg, #141413, #2b2720);
      color: #faf9f6;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 1.3rem;
      font-weight: 800;
      flex-shrink: 0;
    }
    .stories-row {
      display: flex;
      gap: 14px;
      overflow-x: auto;
      padding: 4px 2px 10px;
      margin-bottom: 12px;
      scrollbar-width: none;
    }
    .stories-row::-webkit-scrollbar { display: none; }
    .story-item {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 6px;
      background: none;
      border: none;
      cursor: pointer;
      min-width: 72px;
      padding: 0;
    }
    .story-ring {
      width: 64px;
      height: 64px;
      border-radius: 50%;
      padding: 3px;
      background: linear-gradient(135deg, #141413, #c9971f, #e0b84c);
      transition: transform 0.14s ease;
    }
    .story-item:hover .story-ring { transform: scale(1.06); }
    .story-ring.add {
      background: var(--surface-2);
      border: 1.5px dashed var(--gold-bright);
    }
    .story-inner {
      width: 100%;
      height: 100%;
      border-radius: 50%;
      background: var(--surface);
      border: 2px solid var(--surface);
      display: flex;
      align-items: center;
      justify-content: center;
      font-weight: 800;
      font-size: 1.05rem;
      color: var(--text);
    }
    .story-label {
      font-size: 0.72rem;
      color: var(--muted);
      max-width: 72px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      font-weight: 600;
    }
    .composer-bar {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      padding: 12px 14px;
      display: flex;
      align-items: center;
      gap: 10px;
      margin-bottom: 14px;
      flex-wrap: wrap;
    }
    .composer-prompt {
      flex: 1;
      min-width: 160px;
      text-align: left;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 10px 14px;
      color: var(--muted);
      font-size: 0.88rem;
      cursor: pointer;
    }
    .composer-prompt:hover { border-color: var(--gold-bright); color: var(--text); }
    .card { transition: transform 0.14s ease, box-shadow 0.18s ease; }
    .card:hover { transform: translateY(-1px); box-shadow: 0 2px 4px rgba(20,20,19,0.05), 0 12px 28px rgba(20,20,19,0.08); }
    .react-row { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; }
    .milestone-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 9px 12px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      font-size: 0.86rem;
    }
  </style>
</head>
<body>
  <header>
    <div class="nav">
      <div class="brand">
        <img src="/brand/logo.jpg" alt="ZingSquad logo" style="width:36px;height:36px;border-radius:10px;border:1px solid var(--border);object-fit:cover;" />
        <span>Zing<span style="color:var(--gold);">Squad</span></span>
      </div>
      <div class="controls">
        <select id="userSelect" class="user-select" aria-label="Active fan profile">
          <option value="fan_cricket">fan_cricket</option>
          <option value="fan_football">fan_football</option>
          <option value="demo_user">demo_user</option>
        </select>
        <button class="avatar-btn" id="profileIconBtn" data-tab="profile" title="Open Profile" aria-label="Profile">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <circle cx="12" cy="8" r="4"></circle>
            <path d="M4 20c1.8-4 14.2-4 16 0"></path>
          </svg>
        </button>
      </div>
    </div>
  </header>

  <main>
    <div class="tabs">
      <div class="tab-group">
        <button class="tab active" data-tab="feed">Home Feed</button>
        <button class="tab" data-tab="squads">Squad Rooms</button>
        <button class="tab" data-tab="polls">Match Polls</button>
        <button class="tab" data-tab="clubs">Fan Clubs</button>
        <button class="tab" data-tab="leaderboard">Leaderboard</button>
        <button class="tab" data-tab="saved">Saved <span id="savedCount" style="color:var(--gold);margin-left:2px;"></span></button>
      </div>
      <div class="tab-group" id="sportFilters">
        <button class="chip" data-sport="">All Sports</button>
        <button class="chip" data-sport="cricket">Cricket</button>
        <button class="chip" data-sport="football">Football</button>
      </div>
    </div>

    <section id="content"></section>
  </main>

  <div class="modal-backdrop" id="postModal" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
    <form class="modal" id="postForm" style="gap:12px;">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <h2 id="modalTitle" style="margin:0;font-size:1.08rem;">New Post</h2>
        <select id="postClub" class="user-select" style="padding:5px 10px;font-size:0.8rem;" aria-label="Fan club" required></select>
      </div>
      <textarea id="postHeadline" rows="3" minlength="3" maxlength="240" placeholder="What's the moment?" style="width:100%;background:var(--bg);border:1px solid var(--border);border-radius:14px;padding:12px 14px;font-size:0.98rem;resize:none;" required></textarea>

      <div id="composerPreview" style="display:none;position:relative;border-radius:12px;overflow:hidden;border:1px solid var(--border);max-height:190px;">
        <img id="composerPreviewImg" alt="Preview" style="width:100%;max-height:190px;object-fit:cover;display:block;" />
        <button type="button" id="clearMediaPreview" class="btn" style="position:absolute;top:8px;right:8px;padding:4px 9px;font-size:0.74rem;background:rgba(20,20,19,0.75);color:#fff;border:none;">✕</button>
      </div>

      <div class="tab-group" id="momentTags">
        <button type="button" class="chip" data-moment-tag="thriller">#Thriller</button>
        <button type="button" class="chip" data-moment-tag="clutch">#Clutch</button>
        <button type="button" class="chip" data-moment-tag="robbed">#Robbed</button>
        <button type="button" class="chip" data-moment-tag="stadium">#Stadium</button>
      </div>

      <div id="linkDrawer" style="display:none;gap:8px;flex-direction:column;background:var(--bg);border:1px solid var(--border);border-radius:12px;padding:10px;">
        <div class="two-col">
          <input id="mediaUrl" type="url" placeholder="Paste photo or clip link (https://...)" style="width:100%;background:#fff;border:1px solid var(--border);border-radius:10px;padding:8px 10px;font-size:0.86rem;" />
          <input id="mediaDuration" type="number" min="1" max="120" placeholder="Length in sec (≤ 120)" style="width:100%;background:#fff;border:1px solid var(--border);border-radius:10px;padding:8px 10px;font-size:0.86rem;" />
        </div>
        <select id="mediaType" style="width:100%;background:#fff;border:1px solid var(--border);border-radius:10px;padding:7px 10px;font-size:0.84rem;">
          <option value="video_link">Fan clip link (≤ 2 min)</option>
          <option value="image">Image URL</option>
        </select>
      </div>

      <div id="statDrawer" style="display:none;background:var(--bg);border:1px solid var(--border);border-radius:12px;padding:10px;">
        <div class="two-col">
          <input id="statKey1" placeholder="Stat (e.g. runs / xG)" maxlength="40" style="width:100%;background:#fff;border:1px solid var(--border);border-radius:10px;padding:8px 10px;font-size:0.86rem;" />
          <input id="statVal1" placeholder="Value (e.g. 88 / 1.4)" maxlength="64" style="width:100%;background:#fff;border:1px solid var(--border);border-radius:10px;padding:8px 10px;font-size:0.86rem;" />
        </div>
      </div>

      <input id="mediaFileInput" type="file" accept="image/*,video/*" style="display:none;" />
      <input id="mediaCaption" type="hidden" value="" />

      <div style="display:flex;justify-content:space-between;align-items:center;padding-top:6px;border-top:1px solid var(--border);flex-wrap:wrap;gap:8px;">
        <div style="display:flex;gap:6px;align-items:center;">
          <button type="button" class="btn" id="pickCameraBtn" title="Attach photo or clip" style="padding:7px 11px;">📷 Media</button>
          <button type="button" class="btn" id="toggleLinkDrawer" title="Paste image or video link" style="padding:7px 11px;">🔗 Link</button>
          <button type="button" class="btn" id="toggleStatDrawer" title="Attach optional stat" style="padding:7px 11px;">📊 Stat</button>
        </div>
        <div style="display:flex;gap:8px;">
          <button type="button" class="btn" id="closePostModal">Cancel</button>
          <button type="submit" class="btn btn-primary">Post</button>
        </div>
      </div>
    </form>
  </div>

  <div class="modal-backdrop" id="storyModal" role="dialog" aria-modal="true" aria-labelledby="storyModalTitle">
    <form class="modal" id="storyForm">
      <h2 id="storyModalTitle" style="margin:0;font-size:1.15rem;">Post 24h Match Story</h2>
      <div class="meta">Auto-expires after 24 hours — share pre-match hype or stadium vibes.</div>
      <div class="field">
        <label for="storyClub">Fan Club</label>
        <select id="storyClub" required></select>
      </div>
      <div class="field">
        <label for="storyCaption">Story caption</label>
        <textarea id="storyCaption" rows="2" minlength="2" maxlength="160" placeholder="e.g. Flags up at the stand — match starts in 10 mins!" required></textarea>
      </div>
      <div class="field">
        <label for="storyMediaUrl">Photo URL (optional — https://...)</label>
        <input id="storyMediaUrl" type="url" placeholder="https://example.com/stand-view.jpg" />
      </div>
      <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:4px;">
        <button type="button" class="btn" id="closeStoryModal">Cancel</button>
        <button type="submit" class="btn btn-primary">Share 24h Story</button>
      </div>
    </form>
  </div>

  <div class="modal-backdrop" id="storyViewerModal" role="dialog" aria-modal="true">
    <div class="modal" id="storyViewerBody" style="max-width:420px;"></div>
  </div>

  <div class="modal-backdrop" id="receiptModal" role="dialog" aria-modal="true">
    <div class="modal" id="receiptModalBody" style="max-width:440px;"></div>
  </div>

  <div class="toast" id="toast"></div>

  <script>
    const state = {
      userId: "fan_cricket",
      tab: "feed",
      sport: "cricket",
      clubs: [],
      allClubs: [],
      feedItems: [],
      stories: [],
      squads: [],
      polls: [],
      leaderboard: [],
      wallet: null,
      followedIds: new Set(),
      likedPosts: new Set(),
      saved: new Map(),
      openComments: new Map(),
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

    function fmtDuration(sec) {
      if (!sec) return "";
      const m = Math.floor(sec / 60);
      const s = String(sec % 60).padStart(2, "0");
      return `${m}:${s} / 2:00`;
    }

    function showToast(msg) {
      const el = $("toast");
      el.textContent = msg;
      el.classList.add("show");
      setTimeout(() => el.classList.remove("show"), 2600);
    }

    function clubName(clubId) {
      const found = state.allClubs.find((c) => c.club_id === clubId);
      return found ? found.name : clubId;
    }

    function syncSportChips() {
      document.querySelectorAll("[data-sport]").forEach((el) => {
        el.classList.toggle("active", el.dataset.sport === state.sport);
      });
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

    async function loadAll(applyPreferredSport = false) {
      try {
        const feedData = await api(`/v1/feed?user_id=${encodeURIComponent(state.userId)}&limit=30`);
        if (applyPreferredSport) {
          state.sport = feedData.preferred_sport || "";
          syncSportChips();
        }
        const sportQuery = state.sport ? `&sport=${encodeURIComponent(state.sport)}` : "";
        const [allClubData, filteredClubs, pollData, lbData, walletData, storyData, squadData] = await Promise.all([
          api("/v1/clubs"),
          api(state.sport ? `/v1/clubs?sport=${encodeURIComponent(state.sport)}` : "/v1/clubs"),
          api(`/v1/polls?user_id=${encodeURIComponent(state.userId)}${sportQuery}`),
          api(state.sport ? `/v1/leaderboard?sport=${encodeURIComponent(state.sport)}&limit=10` : "/v1/leaderboard?limit=10"),
          api(`/v1/profile/${encodeURIComponent(state.userId)}`),
          api(`/v1/stories?user_id=${encodeURIComponent(state.userId)}${sportQuery}`),
          api(`/v1/squads?user_id=${encodeURIComponent(state.userId)}${sportQuery}`),
        ]);
        state.allClubs = allClubData.clubs;
        state.clubs = filteredClubs.clubs;
        state.feedItems = feedData.items;
        state.stories = storyData.stories;
        state.squads = squadData.squads;
        state.followedIds = new Set(feedData.followed_club_ids);
        state.polls = pollData.polls;
        state.leaderboard = lbData.entries;
        state.wallet = walletData;
        updateXpPill();
        renderClubOptions();
        render();
      } catch (err) {
        $("content").innerHTML = `<div class="card empty">Could not reach ZingSquad API: ${esc(err.message)}</div>`;
      }
    }

    function updateXpPill() {
      // Reserved for future profile sheet; keep navbar minimal.
    }

    function renderClubOptions() {
      const list = state.clubs.length ? state.clubs : state.allClubs;
      const html = list
        .map((c) => `<option value="${esc(c.club_id)}">${esc(c.name)}</option>`)
        .join("");
      $("postClub").innerHTML = html;
      $("storyClub").innerHTML = html;
    }

    function initials(userId) {
      return String(userId || "ZS").replace(/[^a-zA-Z0-9]/g, "").slice(0, 2).toUpperCase() || "ZS";
    }

    function renderMediaFrame(post) {
      if (post.media_type === "none" && !post.media_caption) return "";
      const sportClass = post.sport === "cricket" ? "media-cricket" : "media-football";
      const hasUrl = post.media_url && (post.media_url.startsWith("https://") || post.media_url.startsWith("http://"));
      const imgTag = post.media_type === "image" && hasUrl ? `<img src="${esc(post.media_url)}" alt="${esc(post.headline)}" loading="lazy" />` : "";
      const playTag = post.media_type === "video_link" ? `<div class="play-center">▶</div>` : "";
      const label = post.media_type === "video_link"
        ? `FAN CLIP · ${fmtDuration(post.media_duration_seconds || 45)}`
        : "FAN PHOTO";
      const linkHtml = post.media_type === "video_link" && hasUrl
        ? `<a href="${esc(post.media_url)}" target="_blank" rel="noopener" class="media-badge">Open Link ↗</a>`
        : `<span class="media-badge">${esc(label)}</span>`;
      return `
        <div class="media-frame ${sportClass}">
          ${imgTag}
          ${playTag}
          <div class="media-overlay">
            <span style="font-size:0.84rem;color:#e8f1ff;">${esc(post.media_caption || "Stadium fan moment")}</span>
            ${linkHtml}
          </div>
        </div>`;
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
      const comments = state.openComments.get(post.post_id);
      const commentsHtml = comments
        ? `<div class="comments-box">
            ${comments.length
              ? comments.map((c) => `<div class="comment-row"><strong>${esc(c.author_id)}:</strong> ${esc(c.body)}</div>`).join("")
              : `<div class="meta">No comments yet — start the debate!</div>`}
            <form class="comment-form" data-comment-form="${esc(post.post_id)}">
              <input placeholder="Add a comment..." maxlength="400" required />
              <button class="btn btn-primary" type="submit">Post</button>
            </form>
          </div>`
        : "";
      return `
        <article class="card">
          <div class="card-top">
            <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
              <span class="pill ${sportClass}">${esc(post.sport)}</span>
              <span class="meta">${esc(clubName(post.club_id))} · @${esc(post.author_id)}</span>
            </div>
            <span class="pill pill-reason">${esc(reasonLabel)}</span>
          </div>
          <h3 class="headline">${esc(post.headline)}</h3>
          ${renderMediaFrame(post)}
          ${statsHtml}
          <div class="actions">
            <div class="actions-left">
              <button class="btn ${state.likedPosts.has(post.post_id) ? "chip active" : ""}" data-like="${esc(post.post_id)}">${state.likedPosts.has(post.post_id) ? "♥" : "♡"} ${esc(post.likes)}</button>
              <button class="btn" data-toggle-comments="${esc(post.post_id)}">💬 Debate</button>
              <button class="btn" data-share="${esc(post.headline)}">Share</button>
            </div>
            <button class="btn" data-save="${esc(post.post_id)}">${isSaved ? "★ Saved" : "☆ Save"}</button>
          </div>
          ${commentsHtml}
        </article>`;
    }

    function render() {
      $("savedCount").textContent = state.saved.size > 0 ? state.saved.size : "";
      const root = $("content");

      if (state.tab === "feed") {
        const storiesHtml = `
          <div class="stories-row" aria-label="24-hour match stories">
            <button class="story-item" data-open-story-create="1">
              <div class="story-ring add"><div class="story-inner" style="color:var(--gold);font-size:1.4rem;">+</div></div>
              <span class="story-label">Your Story</span>
            </button>
            ${state.stories.map((s) => `
              <button class="story-item" data-view-story="${esc(s.story_id)}">
                <div class="story-ring"><div class="story-inner">${esc(initials(s.author_id))}</div></div>
                <span class="story-label">@${esc(s.author_id)}</span>
              </button>`).join("")}
          </div>`;
        const composerHtml = `
          <div class="composer-bar">
            <div class="avatar-btn" style="cursor:default;flex-shrink:0;">${esc(initials(state.userId))}</div>
            <button class="composer-prompt" data-open-post="1">Share a match moment, photo, or victory stat...</button>
            <button class="btn" data-open-story-create="1">+ 24h Story</button>
            <button class="btn btn-primary" data-open-post="1">+ New Post</button>
          </div>`;
        const items = state.sport ? state.feedItems.filter((it) => it.post.sport === state.sport) : state.feedItems;
        const feedHtml = items.length
          ? `<div class="grid">${items.map((it) => renderPostCard(it.post, it.reason.replace(/_/g, " "))).join("")}</div>`
          : `<div class="card empty">No posts for this sport yet. Share the first fan moment!</div>`;
        root.innerHTML = storiesHtml + composerHtml + feedHtml;
      } else if (state.tab === "clubs") {
        const note = state.sport
          ? `<div class="meta" style="margin-bottom:10px;">Showing <strong>${esc(state.sport.toUpperCase())}</strong> clubs matched to your fan profile. Switch chip above to explore all sports.</div>`
          : "";
        root.innerHTML = note + `<div class="grid grid-clubs">${state.clubs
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
      } else if (state.tab === "squads") {
        const defaultSport = state.sport || "cricket";
        const controls = `
          <div class="card" style="margin-bottom:14px;">
            <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between;">
              <div>
                <h3 class="headline">Private Squad &amp; Creator Rooms</h3>
                <div class="meta">One link for your squad or stream. Call matches, talk smack, flex who called it right.</div>
              </div>
              <form id="joinSquadForm" style="display:flex;gap:8px;flex-wrap:wrap;">
                <input id="joinCodeInput" placeholder="Invite code e.g. CRK101" maxlength="12" style="background:var(--bg);border:1px solid var(--border);border-radius:999px;padding:7px 12px;font-size:0.84rem;text-transform:uppercase;width:180px;" required />
                <button class="btn btn-follow" type="submit">Join Room</button>
              </form>
            </div>
            <form id="createSquadForm" style="display:flex;gap:8px;flex-wrap:wrap;margin-top:4px;padding-top:10px;border-top:1px solid var(--border);">
              <input id="squadNameInput" placeholder="New room name" minlength="2" maxlength="60" style="flex:1;min-width:160px;background:var(--bg);border:1px solid var(--border);border-radius:999px;padding:8px 12px;font-size:0.85rem;" required />
              <select id="squadHostType" class="user-select" style="font-size:0.84rem;">
                <option value="friends">Friends Squad</option>
                <option value="creator">Creator Room</option>
              </select>
              <input id="squadSportInput" type="hidden" value="${esc(defaultSport)}" />
              <input id="squadYoutubeInput" type="url" placeholder="YouTube live stream URL (optional)" style="display:none;flex:1;min-width:160px;background:var(--bg);border:1px solid var(--border);border-radius:999px;padding:8px 12px;font-size:0.85rem;" />
              <button class="btn btn-primary" type="submit">Create Room</button>
            </form>
          </div>`;
        const cards = state.squads.map((s) => {
          const hostPill = s.host_type === "creator"
            ? `<span class="pill pill-gold">CREATOR</span>`
            : `<span class="pill pill-reason">SQUAD</span>`;
          const ytLink = s.youtube_url
            ? `<a class="btn" href="${esc(s.youtube_url)}" target="_blank" rel="noopener">YouTube ↗</a>`
            : "";
          return `
            <article class="card">
              <div class="card-top">
                <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
                  <span class="pill ${s.sport === "cricket" ? "pill-cricket" : "pill-football"}">${esc(s.sport)}</span>
                  ${hostPill}
                </div>
                <span class="pill pill-reason" style="font-family:monospace;">${esc(s.invite_code)}</span>
              </div>
              <h3 class="headline">${esc(s.name)}</h3>
              <div class="meta">Host @${esc(s.owner_id)} · ${esc(s.member_count)} members</div>
              <div class="actions">
                <div class="actions-left">
                  <button class="btn btn-follow" data-copy-invite="${esc(s.invite_path)}" data-invite-code="${esc(s.invite_code)}">Copy Invite</button>
                  <button class="btn" data-open-receipt="${esc(s.room_id)}">Flex Card</button>
                  ${ytLink}
                </div>
                ${s.joined ? `<span class="pill pill-cricket">Joined</span>` : `<button class="btn btn-primary" data-quick-join="${esc(s.invite_code)}">Join</button>`}
              </div>
            </article>`;
        }).join("");
        root.innerHTML = controls + `<div class="grid grid-clubs">${cards || `<div class="card empty">No squad rooms yet. Create the first one!</div>`}</div>`;
      } else if (state.tab === "polls") {
        root.innerHTML = state.polls.length
          ? `<div class="grid">${state.polls.map((poll) => {
              const sportClass = poll.sport === "cricket" ? "pill-cricket" : "pill-football";
              const phaseClass = poll.poll_kind === "break"
                ? "pill-gold"
                : (poll.poll_kind === "pre_match" ? "pill-cricket" : "pill-reason");
              const phaseText = poll.poll_kind === "break"
                ? (poll.sport === "cricket" ? "INNINGS BREAK" : "HALFTIME")
                : (poll.poll_kind === "pre_match" ? "PRE-MATCH" : "POST-MATCH");
              const startLabel = new Date(poll.match_starts_at).toLocaleString([], {
                month: "short", day: "numeric", hour: "2-digit", minute: "2-digit"
              });
              const reveal = poll.user_vote !== null || !poll.is_open;
              const opts = poll.options.map((opt, idx) => {
                const count = poll.counts[idx] || 0;
                const pct = poll.total_votes > 0 ? Math.round((count / poll.total_votes) * 100) : 0;
                const selected = poll.user_vote === idx ? "selected" : "";
                const disabledAttr = poll.is_open ? "" : "disabled";
                return `
                  <button class="poll-option ${selected}" data-poll="${esc(poll.poll_id)}" data-opt="${idx}" ${disabledAttr} style="${poll.is_open ? "" : "cursor:default;opacity:0.86;"}">
                    <div class="poll-bar" style="width:${reveal ? pct : 0}%;"></div>
                    <span>${poll.user_vote === idx ? "✓ " : ""}${esc(opt)}</span>
                    <span class="meta">${reveal ? `${pct}% (${count})` : "Call"}</span>
                  </button>`;
              }).join("");
              const footerNote = poll.raw_votes_purged
                ? `${esc(poll.total_votes)} calls · Final verdict saved`
                : `${esc(poll.total_votes)} calls · ${esc(poll.closes_label)}`;
              return `
                <article class="card">
                  <div class="card-top">
                    <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
                      <span class="pill ${sportClass}">${esc(poll.sport)}</span>
                      <span class="pill ${phaseClass}">${phaseText}</span>
                    </div>
                    <span class="meta">${esc(startLabel)}</span>
                  </div>
                  <div style="background:var(--bg);border:1px solid var(--border);border-radius:12px;padding:10px 12px;">
                    <div style="font-weight:800;font-size:0.96rem;">${esc(poll.team_a)} <span style="color:var(--muted);font-weight:500;">vs</span> ${esc(poll.team_b)}</div>
                    <div class="meta">${esc(poll.venue)}</div>
                  </div>
                  <h3 class="headline">${esc(poll.question)}</h3>
                  <div class="grid" style="gap:8px;">${opts}</div>
                  <div class="meta">${footerNote}</div>
                </article>`;
            }).join("")}</div>`
          : `<div class="card empty">No active match polls for this sport right now.</div>`;
      } else if (state.tab === "leaderboard") {
        root.innerHTML = `
          <div class="card">
            <h3 class="headline">Leaderboard</h3>
            <div class="meta">Ranked by posts, match predictions, comments, and likes.</div>
            <div class="grid" style="gap:8px;margin-top:6px;">
              ${state.leaderboard.map((e) => `
                <div class="lb-row">
                  <div class="lb-rank">#${esc(e.rank)}</div>
                  <div>
                    <strong>@${esc(e.user_id)}</strong>
                    <div class="meta">${esc(e.posts_count)} posts · ${esc(e.votes_count)} picks · ${esc(e.comments_count)} comments</div>
                  </div>
                  <span class="pill pill-reason">${esc(e.badge)}</span>
                  <div style="text-align:right;">
                    <div style="font-weight:800;color:var(--text);">${esc(e.xp)} pts</div>
                  </div>
                </div>`).join("")}
            </div>
          </div>`;
      } else if (state.tab === "profile") {
        const w = state.wallet;
        if (!w) {
          root.innerHTML = `<div class="card empty">Loading profile...</div>`;
          return;
        }
        const pct = Math.min(100, Math.round((w.arena_coins / Math.max(1, w.next_reward_target)) * 100));
        const hasMyStory = state.stories.some((s) => s.author_id === w.user_id);
        const followedCount = state.followedIds.size;
        root.innerHTML = `
          <div class="grid" style="gap:14px;">
            <article class="card">
              <div class="card-top" style="align-items:center;">
                <div style="display:flex;align-items:center;gap:14px;">
                  <div class="avatar-lg">${esc(initials(w.user_id))}</div>
                  <div>
                    <h3 class="headline" style="font-size:1.3rem;">@${esc(w.user_id)}</h3>
                    <div class="meta" style="margin-top:2px;">${w.preferred_sport ? `${esc(w.preferred_sport.toUpperCase())} fan` : "All Sports"} · ${esc(followedCount)} clubs followed</div>
                  </div>
                </div>
                <span class="pill pill-gold">${esc(w.badge)}</span>
              </div>
              <div style="background:var(--gold-soft);border:1px solid rgba(184,134,11,0.35);border-radius:14px;padding:16px;">
                <div class="meta">Zing Coins Balance</div>
                <div style="font-size:2rem;font-weight:800;color:var(--gold);margin:4px 0;">${esc(w.arena_coins)} <span style="font-size:0.95rem;color:var(--muted);font-weight:600;">coins</span></div>
                <div style="height:8px;background:rgba(20,20,19,0.08);border-radius:999px;overflow:hidden;margin:10px 0 8px;">
                  <div style="height:100%;width:${pct}%;background:linear-gradient(90deg,#141413,#c9971f);"></div>
                </div>
                <div class="meta">${w.next_reward_remaining > 0 ? `${esc(w.next_reward_remaining)} more coins to unlock ${esc(w.next_reward_name)}` : `Top tier unlocked: ${esc(w.next_reward_name)}`}</div>
              </div>
              <div class="stats-row">
                <div class="stat-box"><div class="stat-val">${esc(w.view_coins)}</div><div class="stat-key">Unique Views (${esc(w.unique_views_received)})</div></div>
                <div class="stat-box"><div class="stat-val">${esc(w.like_coins)}</div><div class="stat-key">Likes Earned</div></div>
                <div class="stat-box"><div class="stat-val">${esc(w.post_coins)}</div><div class="stat-key">Posts (${esc(w.posts_count)})</div></div>
              </div>
            </article>
            <article class="card">
              <h3 class="headline">Creator Milestones</h3>
              <div class="grid" style="gap:8px;margin-top:4px;">
                <div class="milestone-row"><span>Post your first 24h Match Story</span><span class="pill ${hasMyStory ? "pill-cricket" : "pill-reason"}">${hasMyStory ? "Done" : "To do"}</span></div>
                <div class="milestone-row"><span>Follow 2+ Fan Clubs</span><span class="pill ${followedCount >= 2 ? "pill-cricket" : "pill-reason"}">${followedCount >= 2 ? "Done" : `${followedCount}/2`}</span></div>
                <div class="milestone-row"><span>Reach 10 unique post views</span><span class="pill ${w.unique_views_received >= 10 ? "pill-cricket" : "pill-reason"}">${w.unique_views_received >= 10 ? "Done" : `${w.unique_views_received}/10`}</span></div>
              </div>
            </article>
            <article class="card">
              <h3 class="headline">Merch &amp; Club Rewards</h3>
              <div class="meta">Anti-gaming rules: self-views earn 0, duplicate views are ignored, and reach scales on a diminishing curve (10 × √unique views).</div>
              <div class="grid" style="gap:8px;margin-top:4px;">
                ${w.tiers.map((t) => `
                  <div class="lb-row" style="grid-template-columns:1fr auto;">
                    <div><strong>${esc(t.label)}</strong><div class="meta">${esc(t.coins_required)} Zing Coins</div></div>
                    <span class="pill ${t.unlocked ? "pill-cricket" : "pill-reason"}">${t.unlocked ? "Unlocked" : "Locked"}</span>
                  </div>`).join("")}
              </div>
            </article>
          </div>`;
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
        state.sport = sportBtn.dataset.sport;
        syncSportChips();
        await loadAll(false);
        return;
      }

      const likeBtn = event.target.closest("[data-like]");
      if (likeBtn) {
        const postId = likeBtn.dataset.like;
        try {
          const updated = await api(`/v1/posts/${encodeURIComponent(postId)}/like?user_id=${encodeURIComponent(state.userId)}`, { method: "POST", body: "{}" });
          if (updated.liked) {
            state.likedPosts.add(postId);
          } else {
            state.likedPosts.delete(postId);
          }
          state.feedItems = state.feedItems.map((it) =>
            it.post.post_id === postId ? { ...it, post: { ...it.post, likes: updated.likes } } : it
          );
          render();
        } catch (err) {
          showToast("Like failed: " + err.message);
        }
        return;
      }

      const cmtBtn = event.target.closest("[data-toggle-comments]");
      if (cmtBtn) {
        const postId = cmtBtn.dataset.toggleComments;
        if (state.openComments.has(postId)) {
          state.openComments.delete(postId);
        } else {
          const res = await api(`/v1/posts/${encodeURIComponent(postId)}/comments`);
          state.openComments.set(postId, res.comments);
        }
        render();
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
          await navigator.clipboard.writeText(`ZingSquad — ${shareBtn.dataset.share}`);
          showToast("Copied post link text!");
        } catch {
          showToast("Share ready: " + shareBtn.dataset.share);
        }
        return;
      }

      const followBtn = event.target.closest("[data-follow]");
      if (followBtn) {
        const clubId = followBtn.dataset.follow;
        const isFollowing = state.followedIds.has(clubId);
        try {
          if (isFollowing) {
            await api(`/v1/clubs/${encodeURIComponent(clubId)}/follow?user_id=${encodeURIComponent(state.userId)}`, {
              method: "DELETE",
            });
            showToast(`Unfollowed ${clubName(clubId)}`);
          } else {
            const res = await api(`/v1/clubs/${encodeURIComponent(clubId)}/follow`, {
              method: "POST",
              body: JSON.stringify({ user_id: state.userId }),
            });
            showToast(res.already_following ? "Already following club" : `Following ${clubName(clubId)}`);
          }
          await loadAll(false);
        } catch (err) {
          showToast((isFollowing ? "Unfollow" : "Follow") + " failed: " + err.message);
        }
        return;
      }

      const pollBtn = event.target.closest("[data-poll]");
      if (pollBtn) {
        try {
          const res = await api(`/v1/polls/${encodeURIComponent(pollBtn.dataset.poll)}/vote`, {
            method: "POST",
            body: JSON.stringify({ user_id: state.userId, option_index: Number(pollBtn.dataset.opt) }),
          });
          showToast(res.already_voted ? "Vote already recorded" : "Vote recorded");
          await loadAll(false);
        } catch (err) {
          showToast("Vote failed: " + err.message);
        }
      }
    });

    document.addEventListener("submit", async (event) => {
      const cmtForm = event.target.closest("[data-comment-form]");
      if (cmtForm) {
        event.preventDefault();
        const postId = cmtForm.dataset.commentForm;
        const input = cmtForm.querySelector("input");
        const body = input.value.trim();
        if (!body) return;
        try {
          await api(`/v1/posts/${encodeURIComponent(postId)}/comments`, {
            method: "POST",
            body: JSON.stringify({ author_id: state.userId, body }),
          });
          const res = await api(`/v1/posts/${encodeURIComponent(postId)}/comments`);
          state.openComments.set(postId, res.comments);
          showToast("Comment posted");
          await loadAll(false);
        } catch (err) {
          showToast("Comment failed: " + err.message);
        }
      }
    });

    $("userSelect").addEventListener("change", (e) => {
      state.userId = e.target.value;
      state.likedPosts.clear();
      state.openComments.clear();
      loadAll(true);
    });

    function openStoryViewer(story) {
      const sportClass = story.sport === "cricket" ? "media-cricket" : "media-football";
      const imgTag = story.media_url ? `<img src="${esc(story.media_url)}" alt="${esc(story.caption)}" />` : "";
      const emojis = [["fire", "🔥"], ["trophy", "🏆"], ["clap", "👏"], ["zing", "⚡"]];
      const mine = new Set(story.user_reactions || []);
      $("storyViewerBody").innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <div style="display:flex;align-items:center;gap:8px;">
            <div class="avatar-btn" style="width:32px;height:32px;font-size:0.74rem;cursor:default;">${esc(initials(story.author_id))}</div>
            <div>
              <strong style="font-size:0.9rem;">@${esc(story.author_id)}</strong>
              <div class="meta">${esc(clubName(story.club_id))} · ${esc(story.hours_left)}h left</div>
            </div>
          </div>
          <button class="btn" id="closeStoryViewer">Close</button>
        </div>
        <div class="media-frame ${sportClass}" style="min-height:240px;">
          ${imgTag}
          <div class="media-overlay">
            <span style="font-size:0.98rem;font-weight:600;color:#fff;">${esc(story.caption)}</span>
          </div>
        </div>
        <div class="react-row">
          ${emojis.map(([key, icon]) => `<button class="btn ${mine.has(key) ? "btn-follow" : ""}" data-react-story="${esc(story.story_id)}" data-reaction="${key}">${icon} ${esc(story.reactions[key] || 0)}</button>`).join("")}
        </div>`;
      $("storyViewerModal").classList.add("open");
      $("closeStoryViewer").onclick = () => $("storyViewerModal").classList.remove("open");
    }

    document.addEventListener("click", (event) => {
      if (event.target.closest("[data-open-post]")) {
        $("postModal").classList.add("open");
        return;
      }
      if (event.target.closest("[data-open-story-create]")) {
        $("storyModal").classList.add("open");
        return;
      }
      const viewStoryBtn = event.target.closest("[data-view-story]");
      if (viewStoryBtn) {
        const story = state.stories.find((s) => s.story_id === viewStoryBtn.dataset.viewStory);
        if (story) openStoryViewer(story);
        return;
      }
      const reactBtn = event.target.closest("[data-react-story]");
      if (reactBtn) {
        api(`/v1/stories/${encodeURIComponent(reactBtn.dataset.reactStory)}/react`, {
          method: "POST",
          body: JSON.stringify({ reaction: reactBtn.dataset.reaction, user_id: state.userId }),
        }).then((updated) => {
          state.stories = state.stories.map((s) => (s.story_id === updated.story_id ? updated : s));
          openStoryViewer(updated);
        }).catch((err) => showToast("Reaction failed: " + err.message));
      }
    });

    $("closePostModal").addEventListener("click", () => $("postModal").classList.remove("open"));
    $("postModal").addEventListener("click", (e) => {
      if (e.target === $("postModal")) $("postModal").classList.remove("open");
    });
    $("closeStoryModal").addEventListener("click", () => $("storyModal").classList.remove("open"));
    $("storyModal").addEventListener("click", (e) => {
      if (e.target === $("storyModal")) $("storyModal").classList.remove("open");
    });
    $("storyViewerModal").addEventListener("click", (e) => {
      if (e.target === $("storyViewerModal")) $("storyViewerModal").classList.remove("open");
    });
    $("receiptModal").addEventListener("click", (e) => {
      if (e.target === $("receiptModal")) $("receiptModal").classList.remove("open");
    });

    document.addEventListener("click", async (event) => {
      const copyBtn = event.target.closest("[data-copy-invite]");
      if (copyBtn) {
        const url = `${window.location.origin}${copyBtn.dataset.copyInvite}`;
        try {
          await navigator.clipboard.writeText(url);
          showToast(`Invite copied: ${copyBtn.dataset.inviteCode}`);
        } catch {
          showToast(`Share code: ${copyBtn.dataset.inviteCode}`);
        }
        return;
      }
      const qJoinBtn = event.target.closest("[data-quick-join]");
      if (qJoinBtn) {
        try {
          await api("/v1/squads/join", {
            method: "POST",
            body: JSON.stringify({ invite_code: qJoinBtn.dataset.quickJoin, user_id: state.userId }),
          });
          showToast("Joined squad room");
          await loadAll(false);
        } catch (err) {
          showToast("Could not join: " + err.message);
        }
        return;
      }
      const recBtn = event.target.closest("[data-open-receipt]");
      if (recBtn) {
        try {
          const r = await api(`/v1/squads/${encodeURIComponent(recBtn.dataset.openReceipt)}/receipt`);
          $("receiptModalBody").innerHTML = `
            <div style="background:linear-gradient(145deg,#141413,#28231a);color:#faf9f6;border:1px solid #c9971f;border-radius:16px;padding:20px;display:flex;flex-direction:column;gap:12px;">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <span style="font-weight:800;letter-spacing:-0.01em;">Zing<span style="color:#c9971f;">Squad</span> Flex Card</span>
                <span class="pill pill-gold">${esc(r.invite_code)}</span>
              </div>
              <div style="font-size:1.15rem;font-weight:800;">${esc(r.room_name)}</div>
              <div style="color:#cfc6b3;font-size:0.86rem;">${esc(r.match_label)} · ${esc(r.total_members)} members</div>
              <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;background:rgba(255,255,255,0.06);border-radius:12px;padding:12px;">
                <div><div style="font-size:0.68rem;color:#cfc6b3;text-transform:uppercase;">Top Caller</div><div style="font-weight:800;color:#e5be54;margin-top:2px;">@${esc(r.top_caller)}</div></div>
                <div><div style="font-size:0.68rem;color:#cfc6b3;text-transform:uppercase;">Call Accuracy</div><div style="font-weight:800;color:#fff;margin-top:2px;">${esc(r.accuracy_pct)}%</div></div>
              </div>
              <div style="font-size:0.8rem;color:#cfc6b3;">Pure game knowledge · No luck, just ball</div>
            </div>
            <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:4px;">
              <button class="btn" id="closeReceiptModal">Close</button>
              <button class="btn btn-primary" id="copyReceiptBtn">Copy Share Text</button>
            </div>`;
          $("receiptModal").classList.add("open");
          $("closeReceiptModal").onclick = () => $("receiptModal").classList.remove("open");
          $("copyReceiptBtn").onclick = async () => {
            try {
              await navigator.clipboard.writeText(r.share_text);
              showToast("Flex Card copied for WhatsApp / Instagram");
            } catch {
              showToast("Ready to share");
            }
          };
        } catch (err) {
          showToast("Flex Card failed: " + err.message);
        }
      }
    });

    document.addEventListener("submit", async (event) => {
      const joinForm = event.target.closest("#joinSquadForm");
      if (joinForm) {
        event.preventDefault();
        const code = $("joinCodeInput").value.trim().toUpperCase();
        try {
          await api("/v1/squads/join", {
            method: "POST",
            body: JSON.stringify({ invite_code: code, user_id: state.userId }),
          });
          showToast(`Joined room ${code}`);
          await loadAll(false);
        } catch (err) {
          showToast("Invalid invite code");
        }
        return;
      }
      const createForm = event.target.closest("#createSquadForm");
      if (createForm) {
        event.preventDefault();
        try {
          const created = await api("/v1/squads", {
            method: "POST",
            body: JSON.stringify({
              name: $("squadNameInput").value.trim(),
              sport: $("squadSportInput").value || "cricket",
              owner_id: state.userId,
              host_type: $("squadHostType").value,
              youtube_url: $("squadHostType").value === "creator" ? ($("squadYoutubeInput").value.trim() || null) : null,
            }),
          });
          showToast(`Created room · Code ${created.invite_code}`);
          await loadAll(false);
        } catch (err) {
          showToast("Could not create room: " + err.message);
        }
      }
    });

    document.addEventListener("change", (event) => {
      if (event.target && event.target.id === "squadHostType") {
        const ytInput = $("squadYoutubeInput");
        if (!ytInput) return;
        const isCreator = event.target.value === "creator";
        ytInput.style.display = isCreator ? "" : "none";
        if (!isCreator) ytInput.value = "";
      }
    });

    // Auto-join squad room if opened via ?squad=CODE invite link
    const urlParams = new URLSearchParams(window.location.search);
    const inviteParam = urlParams.get("squad");
    if (inviteParam) {
      api("/v1/squads/join", {
        method: "POST",
        body: JSON.stringify({ invite_code: inviteParam.trim().toUpperCase(), user_id: state.userId }),
      }).then((joined) => {
        state.tab = "squads";
        document.querySelectorAll("[data-tab]").forEach((el) => el.classList.toggle("active", el.dataset.tab === "squads"));
        showToast(`Joined ${joined.name}`);
        loadAll(true);
      }).catch(() => loadAll(true));
    }

    $("storyForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const club = state.allClubs.find((c) => c.club_id === $("storyClub").value);
      if (!club) return;
      const mediaUrl = $("storyMediaUrl").value.trim() || null;
      try {
        await api("/v1/stories", {
          method: "POST",
          body: JSON.stringify({
            author_id: state.userId,
            club_id: club.club_id,
            sport: club.sport,
            caption: $("storyCaption").value.trim(),
            media_type: mediaUrl ? "image" : "none",
            media_url: mediaUrl,
          }),
        });
        $("storyForm").reset();
        $("storyModal").classList.remove("open");
        showToast("24h story posted");
        await loadAll(false);
      } catch (err) {
        showToast("Could not post story: " + err.message);
      }
    });

    let selectedMomentTag = "";
    let pickedLocalMedia = null; // { name, kind: "image"|"video_link", duration: number|null }

    $("pickCameraBtn").addEventListener("click", () => $("mediaFileInput").click());
    $("mediaFileInput").addEventListener("change", (e) => {
      const file = e.target.files && e.target.files[0];
      if (!file) return;
      const isVideo = file.type.startsWith("video/");
      pickedLocalMedia = { name: file.name, kind: isVideo ? "video_link" : "image", duration: null };
      $("mediaCaption").value = file.name.slice(0, 140);
      if (isVideo) {
        const video = document.createElement("video");
        video.preload = "metadata";
        video.onloadedmetadata = () => {
          URL.revokeObjectURL(video.src);
          const secs = Math.round(video.duration || 0);
          if (secs > 120) {
            showToast("Clips must be 2 minutes or shorter");
            pickedLocalMedia = null;
            $("mediaFileInput").value = "";
            return;
          }
          pickedLocalMedia.duration = Math.max(1, secs);
          showToast(`Clip attached (${secs}s)`);
        };
        video.src = URL.createObjectURL(file);
      } else {
        const reader = new FileReader();
        reader.onload = () => {
          $("composerPreviewImg").src = String(reader.result);
          $("composerPreview").style.display = "block";
        };
        reader.readAsDataURL(file);
      }
    });
    $("clearMediaPreview").addEventListener("click", () => {
      pickedLocalMedia = null;
      $("mediaFileInput").value = "";
      $("mediaCaption").value = "";
      $("composerPreview").style.display = "none";
    });
    $("toggleLinkDrawer").addEventListener("click", () => {
      const el = $("linkDrawer");
      el.style.display = el.style.display === "none" ? "flex" : "none";
    });
    $("toggleStatDrawer").addEventListener("click", () => {
      const el = $("statDrawer");
      el.style.display = el.style.display === "none" ? "block" : "none";
    });
    document.addEventListener("click", (event) => {
      const chip = event.target.closest("[data-moment-tag]");
      if (!chip) return;
      const tag = chip.dataset.momentTag;
      selectedMomentTag = selectedMomentTag === tag ? "" : tag;
      document.querySelectorAll("[data-moment-tag]").forEach((el) => {
        el.classList.toggle("active", el.dataset.momentTag === selectedMomentTag);
      });
    });

    $("postForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const club = state.allClubs.find((c) => c.club_id === $("postClub").value);
      if (!club) return;

      const stats = {};
      const k = $("statKey1").value.trim();
      const rawV = $("statVal1").value.trim();
      if (k && rawV) {
        const num = Number(rawV);
        stats[k] = Number.isFinite(num) ? num : rawV;
      }

      const mediaUrl = $("mediaUrl").value.trim() || null;
      const rawDur = $("mediaDuration").value.trim();
      const mediaType = pickedLocalMedia
        ? pickedLocalMedia.kind
        : (mediaUrl ? $("mediaType").value : "none");
      const mediaDuration = pickedLocalMedia && pickedLocalMedia.duration
        ? pickedLocalMedia.duration
        : (rawDur ? Number(rawDur) : null);
      const mediaCaption = $("mediaCaption").value.trim() || (pickedLocalMedia ? pickedLocalMedia.name : null);
      const tags = [club.sport, club.club_id];
      if (selectedMomentTag) tags.push(selectedMomentTag);

      try {
        await api("/v1/posts", {
          method: "POST",
          body: JSON.stringify({
            author_id: state.userId,
            club_id: club.club_id,
            sport: club.sport,
            headline: $("postHeadline").value.trim(),
            stats,
            tags,
            media_type: mediaType,
            media_url: mediaUrl,
            media_caption: mediaCaption,
            media_duration_seconds: mediaDuration,
          }),
        });
        $("postForm").reset();
        pickedLocalMedia = null;
        selectedMomentTag = "";
        $("composerPreview").style.display = "none";
        $("linkDrawer").style.display = "none";
        $("statDrawer").style.display = "none";
        document.querySelectorAll("[data-moment-tag]").forEach((el) => el.classList.remove("active"));
        $("postModal").classList.remove("open");
        state.tab = "feed";
        document.querySelectorAll("[data-tab]").forEach((el) => el.classList.toggle("active", el.dataset.tab === "feed"));
        showToast("Posted!");
        await loadAll(false);
      } catch (err) {
        showToast("Could not post: " + err.message);
      }
    });

    syncSportChips();
    if (!urlParams.get("squad")) {
      loadAll(true);
    }
  </script>
</body>
</html>
"""
