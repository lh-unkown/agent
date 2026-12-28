from __future__ import annotations

OFFICE_HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <meta name="theme-color" content="#040710" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
  <meta name="apple-mobile-web-app-title" content="ZoomedSecrets" />
  <link rel="manifest" href="/manifest.webmanifest" />
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ccircle cx='16' cy='16' r='14' fill='%2305070f' stroke='%2322d3ee' stroke-width='2'/%3E%3Ccircle cx='16' cy='16' r='6' fill='none' stroke='%23c084fc' stroke-width='2'/%3E%3C/svg%3E" />
  <title>ZoomedSecrets HQ — Live Agents Office</title>
  <style>
    :root {
      --bg: #040710;
      --panel: #0b1224;
      --panel-2: #111c36;
      --border: #203152;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --cyan: #22d3ee;
      --violet: #c084fc;
      --gold: #facc15;
      --emerald: #34d399;
      --rose: #f43f5e;
      --amber: #f59e0b;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; font-family: Inter, system-ui, -apple-system, sans-serif;
      background:
        radial-gradient(circle at 18% 0%, rgba(34,211,238,0.09), transparent 36%),
        radial-gradient(circle at 86% 12%, rgba(192,132,252,0.11), transparent 38%),
        var(--bg);
      color: var(--text); min-height: 100vh;
    }
    header {
      padding: 12px 20px; border-bottom: 1px solid var(--border);
      display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
      position: sticky; top: 0; background: rgba(4,7,16,0.93); backdrop-filter: blur(12px); z-index: 30;
    }
    .brand { display: flex; align-items: center; gap: 11px; }
    .pulse-dot { width: 11px; height: 11px; border-radius: 50%; background: var(--emerald); box-shadow: 0 0 12px var(--emerald); }
    .pulse-dot.meeting { background: var(--violet); box-shadow: 0 0 14px var(--violet); animation: pulse 1s infinite; }
    .pulse-dot.awaiting_boss { background: var(--gold); box-shadow: 0 0 14px var(--gold); animation: pulse 1.2s infinite; }
    .pulse-dot.producing { background: var(--cyan); box-shadow: 0 0 14px var(--cyan); animation: pulse 0.9s infinite; }
    @keyframes pulse { 0%,100% { transform: scale(1); opacity: 1; } 50% { transform: scale(1.32); opacity: 0.55; } }
    h1 { font-size: 16.5px; margin: 0; }
    .sub { font-size: 11.5px; color: var(--muted); }
    .pill {
      display: inline-flex; align-items: center; gap: 5px; padding: 4px 10px; border-radius: 999px;
      font-size: 11px; font-weight: 600; border: 1px solid var(--border); background: var(--panel-2); color: var(--text);
    }
    .pill.cyan { border-color: rgba(34,211,238,0.45); color: var(--cyan); }
    .pill.gold { border-color: rgba(250,204,21,0.5); color: var(--gold); background: rgba(250,204,21,0.08); }
    .pill.ok { border-color: rgba(52,211,153,0.45); color: var(--emerald); }
    .pill.violet { border-color: rgba(192,132,252,0.45); color: var(--violet); }
    main { max-width: 1460px; margin: 0 auto; padding: 14px 18px 60px; display: grid; gap: 15px; }
    .top-bar { display: flex; gap: 8px; align-items: center; justify-content: space-between; flex-wrap: wrap; }
    .card {
      background: rgba(11,18,36,0.92); border: 1px solid var(--border); border-radius: 16px; padding: 14px;
      box-shadow: 0 10px 35px rgba(0,0,0,0.35);
    }
    button {
      background: linear-gradient(135deg, #06b6d4, #6366f1); color: #fff; border: none;
      border-radius: 9px; padding: 8px 13px; font-weight: 600; font-size: 12px; cursor: pointer;
      transition: transform 0.12s, opacity 0.15s;
    }
    button:hover:not(:disabled) { transform: translateY(-1px); }
    button:disabled { opacity: 0.45; cursor: not-allowed; }
    button.secondary { background: var(--panel-2); border: 1px solid var(--border); color: var(--text); }
    button.scene-btn { background: #0f1a33; border: 1px solid #263a61; color: #cbd5e1; padding: 5px 10px; font-size: 11px; border-radius: 8px; }
    button.scene-btn:hover { border-color: var(--cyan); color: #fff; }
    button.gold { background: linear-gradient(135deg, #eab308, #f97316); color: #05070f; font-weight: 700; }
    button.ok { background: rgba(52,211,153,0.18); border: 1px solid rgba(52,211,153,0.5); color: #6ee7b7; }
    button.danger { background: rgba(244,63,94,0.18); border: 1px solid rgba(244,63,94,0.5); color: #fda4af; }

    /* Layout Grid */
    .office-layout { display: grid; grid-template-columns: 1.68fr 0.72fr; gap: 14px; align-items: stretch; }
    @media (max-width: 1120px) { .office-layout { grid-template-columns: 1fr; } }

    /* Top-Down Architectural Floorplan */
    .floorplan {
      position: relative; width: 100%; aspect-ratio: 16 / 9.8; min-height: 520px;
      border-radius: 14px; overflow: hidden; border: 2px solid #2b4269;
      background: #131d30; /* hallway base */
      background-image:
        linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
      background-size: 28px 28px;
      box-shadow: inset 0 0 40px rgba(0,0,0,0.45);
    }
    .room {
      position: absolute; border-radius: 10px; overflow: hidden;
      box-shadow: inset 0 0 28px rgba(0,0,0,0.35);
    }
    .room-tag {
      position: absolute; top: 8px; left: 10px; z-index: 3;
      padding: 3px 9px; border-radius: 6px; font-size: 10px; font-weight: 800;
      letter-spacing: 0.9px; text-transform: uppercase;
      background: rgba(5,9,20,0.82); border: 1px solid rgba(255,255,255,0.16);
      backdrop-filter: blur(4px);
    }
    /* Doorway cutouts */
    .door {
      position: absolute; background: #131d30; z-index: 4;
      box-shadow: inset 0 0 0 1px rgba(34,211,238,0.25);
    }

    /* 1. Office Area — Warm Dark Wood Plank Floor */
    .room-office {
      left: 2%; top: 4%; width: 56%; height: 53%;
      border: 3px solid #354e75;
      background:
        repeating-linear-gradient(0deg, rgba(255,255,255,0.025) 0 1px, transparent 1px 18px),
        linear-gradient(135deg, #1b2434 0%, #17202f 100%);
    }
    .room-office .room-tag { color: #38bdf8; border-color: rgba(56,189,248,0.4); }

    /* 2. Meeting Room — Glass-Walled Navy Acoustic Carpet */
    .room-meeting {
      left: 60%; top: 4%; width: 38%; height: 53%;
      border: 3px solid rgba(34,211,238,0.58);
      background:
        radial-gradient(circle at 50% 54%, rgba(34,211,238,0.12), transparent 62%),
        linear-gradient(160deg, #101b36 0%, #0d162c 100%);
      transition: border-color 0.3s, box-shadow 0.3s;
    }
    .room-meeting.active {
      border-color: #c084fc;
      box-shadow: inset 0 0 42px rgba(192,132,252,0.25), 0 0 28px rgba(192,132,252,0.22);
    }
    .room-meeting .room-tag { color: #c084fc; border-color: rgba(192,132,252,0.45); }

    /* 3. TV Lobby — Cozy Dark Lounge Rug */
    .room-lobby {
      left: 2%; top: 61%; width: 40%; height: 35%;
      border: 3px solid #405275;
      background:
        radial-gradient(circle at 52% 55%, rgba(99,102,241,0.14), transparent 68%),
        linear-gradient(135deg, #1a1f36 0%, #14192b 100%);
    }
    .room-lobby .room-tag { color: #a78bfa; border-color: rgba(167,139,250,0.45); }

    /* 4. Boss Cabin — Executive Gold-Trimmed Suite */
    .room-boss {
      left: 44%; top: 61%; width: 16%; height: 35%;
      border: 3px solid rgba(250,204,21,0.45);
      background:
        radial-gradient(circle at 50% 58%, rgba(250,204,21,0.12), transparent 72%),
        linear-gradient(180deg, #1b1929 0%, #141320 100%);
      cursor: pointer; transition: all 0.25s;
    }
    .room-boss.waiting {
      border-color: var(--gold);
      box-shadow: inset 0 0 32px rgba(250,204,21,0.22), 0 0 26px rgba(250,204,21,0.35);
      animation: bossPulse 1.6s infinite;
    }
    @keyframes bossPulse { 0%,100% { box-shadow: inset 0 0 24px rgba(250,204,21,0.18), 0 0 18px rgba(250,204,21,0.25); } 50% { box-shadow: inset 0 0 36px rgba(250,204,21,0.34), 0 0 34px rgba(250,204,21,0.55); } }
    .room-boss .room-tag { color: var(--gold); border-color: rgba(250,204,21,0.5); }

    /* 5. Tea Area — Ceramic Check Tile Floor */
    .room-tea {
      left: 62%; top: 61%; width: 36%; height: 35%;
      border: 3px solid #4e6268;
      background-color: #1c242b;
      background-image:
        linear-gradient(45deg, rgba(255,255,255,0.03) 25%, transparent 25%),
        linear-gradient(-45deg, rgba(255,255,255,0.03) 25%, transparent 25%),
        linear-gradient(45deg, transparent 75%, rgba(255,255,255,0.03) 75%),
        linear-gradient(-45deg, transparent 75%, rgba(255,255,255,0.03) 75%);
      background-size: 26px 26px;
      background-position: 0 0, 0 13px, 13px -13px, -13px 0;
    }
    .room-tea .room-tag { color: #fbbf24; border-color: rgba(251,191,36,0.45); }

    /* Top-Down Furniture (SVG Layer) */
    .furn-svg { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 2; }

    /* Animated Coffee/Tea Steam */
    .steam {
      position: absolute; width: 6px; height: 14px; border-radius: 50%;
      background: rgba(255,255,255,0.35); filter: blur(2px);
      animation: steamRise 2.1s infinite ease-in-out; pointer-events: none; z-index: 5;
    }
    @keyframes steamRise {
      0% { opacity: 0; transform: translateY(4px) scale(0.8); }
      45% { opacity: 0.7; }
      100% { opacity: 0; transform: translateY(-16px) scale(1.4); }
    }

    /* TV Screen Live Glow */
    .tv-screen {
      position: absolute; left: 4.5%; bottom: 5.2%; width: 25%; height: 4.2%;
      border-radius: 4px; background: linear-gradient(90deg, #06b6d4, #6366f1, #ec4899, #06b6d4);
      background-size: 220% 100%; animation: tvGlow 4s linear infinite;
      border: 1.5px solid #e2e8f0; box-shadow: 0 -6px 22px rgba(34,211,238,0.45);
      display: flex; align-items: center; justify-content: center; white-space: nowrap; overflow: hidden;
      font-size: 7.5px; font-weight: 800; letter-spacing: 0.6px; color: #fff; z-index: 5;
    }
    @keyframes tvGlow { 0% { background-position: 0% 50%; } 100% { background-position: 200% 50%; } }

    .meet-screen {
      position: absolute; left: 67%; top: 10.6%; width: 24%; height: 4.2%;
      border-radius: 4px; background: linear-gradient(90deg, #0f172a, #1e3a8a, #0f172a);
      border: 1.5px solid rgba(34,211,238,0.75); box-shadow: 0 5px 18px rgba(34,211,238,0.35);
      display: flex; align-items: center; justify-content: center; white-space: nowrap;
      font-size: 7.5px; font-weight: 800; color: #67e8f9; letter-spacing: 0.7px; z-index: 5;
    }

    /* Spinning Earth Hologram inside Meeting Room Table */
    .holo-globe {
      position: absolute; left: 79%; top: 32.5%; transform: translate(-50%, -50%);
      width: 46px; height: 46px; border-radius: 50%; z-index: 4; pointer-events: none;
      border: 1.5px solid rgba(34,211,238,0.85);
      background:
        repeating-linear-gradient(90deg, transparent 0 9px, rgba(34,211,238,0.3) 10px),
        repeating-linear-gradient(0deg, transparent 0 9px, rgba(192,132,252,0.28) 10px),
        radial-gradient(circle at 35% 30%, rgba(34,211,238,0.5), rgba(12,30,53,0.92));
      box-shadow: 0 0 18px rgba(34,211,238,0.65);
      animation: spinGlobe 8s linear infinite;
    }
    @keyframes spinGlobe { from { transform: translate(-50%,-50%) rotate(0deg); } to { transform: translate(-50%,-50%) rotate(360deg); } }

    .boss-status-pill {
      position: absolute; left: 52%; bottom: 6%; transform: translateX(-50%);
      z-index: 5; font-size: 8px; font-weight: 700; text-align: center;
      padding: 2px 6px; border-radius: 8px; background: rgba(5,7,15,0.9);
      border: 1px solid rgba(250,204,21,0.5); color: #fde047; white-space: nowrap;
    }

    /* Top-Down Agent Worker Avatars (Shoulders + Head + Monogram) */
    .worker {
      position: absolute; transform: translate(-50%, -50%);
      transition: left 1.15s cubic-bezier(0.22, 1, 0.36, 1), top 1.15s cubic-bezier(0.22, 1, 0.36, 1);
      display: flex; flex-direction: column; align-items: center; z-index: 10; width: 60px; cursor: default;
    }
    .worker:hover { z-index: 25; }
    .worker-body {
      position: relative; width: 40px; height: 26px; display: flex; align-items: center; justify-content: center;
    }
    .shoulders {
      width: 36px; height: 18px; border-radius: 12px 12px 9px 9px;
      background: var(--wcolor, #22d3ee); opacity: 0.92;
      border: 1.5px solid rgba(255,255,255,0.55); box-shadow: 0 3px 10px rgba(0,0,0,0.55);
    }
    .head {
      position: absolute; top: -6px; width: 22px; height: 22px; border-radius: 50%;
      background: #f8fafc; color: #05070f; font-size: 8.5px; font-weight: 900;
      display: flex; align-items: center; justify-content: center;
      border: 2px solid var(--wcolor, #22d3ee); box-shadow: 0 2px 8px rgba(0,0,0,0.5);
    }
    .worker-badge {
      position: absolute; right: -4px; top: -8px; font-size: 10.5px; line-height: 1;
      filter: drop-shadow(0 1px 3px rgba(0,0,0,0.7));
    }
    .worker.working .worker-body { animation: bob 0.8s ease-in-out infinite; }
    .worker.working .head { box-shadow: 0 0 16px #22d3ee; }
    .worker.discussing .worker-body { animation: bob 1.1s ease-in-out infinite; }
    .worker.discussing .head { box-shadow: 0 0 16px #c084fc; }
    .worker.waiting_for_boss .head { box-shadow: 0 0 18px #facc15; }
    .worker.break .worker-body { animation: bob 1.9s ease-in-out infinite; }
    .worker.done .head { box-shadow: 0 0 14px #34d399; }
    .worker.error .head { box-shadow: 0 0 16px #f43f5e; }
    @keyframes bob { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-3px); } }
    .worker-name {
      margin-top: 2px; font-size: 9px; font-weight: 700; white-space: nowrap;
      padding: 1px 5px; border-radius: 5px; background: rgba(4,7,16,0.9); border: 1px solid rgba(255,255,255,0.14);
    }
    .speech-bubble {
      position: absolute; bottom: 44px; left: 50%; transform: translateX(-50%);
      width: max-content; max-width: 128px; padding: 3px 7px; border-radius: 8px;
      font-size: 9px; line-height: 1.25; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
      background: rgba(8,14,28,0.96); color: #f8fafc; border: 1px solid rgba(34,211,238,0.65);
      box-shadow: 0 6px 18px rgba(0,0,0,0.5); z-index: 20; pointer-events: none; text-align: center;
    }
    .speech-bubble::after {
      content: ""; position: absolute; bottom: -4px; left: 50%; transform: translateX(-50%) rotate(45deg);
      width: 7px; height: 7px; background: rgba(8,14,28,0.96);
      border-right: 1px solid rgba(34,211,238,0.65); border-bottom: 1px solid rgba(34,211,238,0.65);
    }
    .packet-orb {
      position: absolute; width: 12px; height: 12px; border-radius: 50%;
      background: radial-gradient(circle, #fff, var(--cyan)); box-shadow: 0 0 16px var(--cyan);
      transform: translate(-50%, -50%); z-index: 15; pointer-events: none;
      transition: left 0.9s ease-in-out, top 0.9s ease-in-out, opacity 0.25s;
    }

    /* WhatsApp-style Team Chat Panel */
    .feed-panel {
      display: flex; flex-direction: column; height: 100%; min-height: 520px; min-width: 0; max-width: 100%;
      overflow: hidden; background: #0b141a; border: 1px solid #1f2c34; padding: 0 !important;
    }
    .wa-header {
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      padding: 10px 12px; background: #202c33; border-bottom: 1px solid #2a3942; flex-shrink: 0;
    }
    .wa-avatar {
      width: 36px; height: 36px; border-radius: 50%; flex-shrink: 0;
      background: linear-gradient(135deg, #00a884, #22d3ee); color: #05070f;
      font-weight: 900; font-size: 14px; display: flex; align-items: center; justify-content: center;
    }
    .wa-title { font-size: 14px; font-weight: 700; color: #e9edef; line-height: 1.2; }
    .wa-sub { font-size: 11px; color: #8696a0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .wa-task-toggle {
      padding: 4px 9px; font-size: 10.5px; font-weight: 700; border-radius: 999px;
      background: #111b21; color: #e9edef; border: 1px solid #2a3942; min-height: 28px; cursor: pointer;
    }
    .feed-list {
      flex: 1; min-height: 0; min-width: 0; overflow-y: auto; overflow-x: hidden;
      display: flex; flex-direction: column; gap: 6px; padding: 12px 10px; max-height: 445px;
      background-color: #0b141a;
      background-image: radial-gradient(rgba(134,150,160,0.09) 1px, transparent 1px);
      background-size: 18px 18px;
    }
    .msg {
      position: relative; background: #202c33; color: #e9edef;
      border-radius: 0 10px 10px 10px; padding: 6px 10px 6px 10px;
      font-size: 13.5px; line-height: 1.38; max-width: 84%; min-width: 68px; width: fit-content;
      align-self: flex-start; box-shadow: 0 1px 1px rgba(0,0,0,0.28);
      box-sizing: border-box; overflow-wrap: anywhere; word-break: break-word;
    }
    .msg.boss-msg {
      background: #005c4b; color: #e9edef;
      border-radius: 10px 0 10px 10px; align-self: flex-end; max-width: 82%; margin-left: 0;
    }
    .wa-sender { font-size: 11.5px; font-weight: 700; margin-bottom: 2px; line-height: 1.2; }
    .wa-topic { font-size: 10.5px; color: #8696a0; margin-bottom: 2px; font-style: italic; }
    .wa-body { white-space: pre-line; overflow-wrap: anywhere; word-break: break-word; }
    .wa-body code {
      background: rgba(11,20,26,0.55); padding: 1px 5px; border-radius: 5px;
      font-size: 12px; color: #7dd3fc; font-family: ui-monospace, SFMono-Regular, monospace;
    }
    .wa-meta {
      display: flex; justify-content: flex-end; align-items: center; gap: 3px;
      margin-top: 2px; font-size: 10px; color: rgba(233,237,239,0.62); line-height: 1;
    }
    .wa-ticks { color: #53bdeb; font-size: 11px; letter-spacing: -1px; font-weight: 700; }
    .wa-date-pill {
      align-self: center; font-size: 10.5px; color: #8696a0; background: #182229;
      padding: 3px 10px; border-radius: 8px; margin: 4px 0; box-shadow: 0 1px 1px rgba(0,0,0,0.2);
    }
    .chat-composer {
      padding: 6px 8px 8px; background: #0b141a; border-top: 1px solid #1f2c34;
      display: flex; flex-direction: column; gap: 6px; min-width: 0; max-width: 100%; flex-shrink: 0;
    }
    .chip-strip {
      display: flex; gap: 5px; overflow-x: auto; flex-wrap: nowrap; -webkit-overflow-scrolling: touch;
      scrollbar-width: none; padding-bottom: 1px; max-width: 100%; min-width: 0;
    }
    .chip-strip::-webkit-scrollbar { display: none; }
    .chip-btn {
      flex: 0 0 auto; padding: 4px 10px; font-size: 11px; font-weight: 600;
      border-radius: 999px; background: #202c33; color: #aebac1; border: 1px solid #2a3942;
      cursor: pointer; min-height: 26px;
    }
    .chip-btn.active { background: rgba(0,168,132,0.22); border-color: #00a884; color: #e9edef; }
    .chip-btn.task-active { background: rgba(250,204,21,0.2); border-color: var(--gold); color: #fef08a; }
    .chat-input-row { display: flex; gap: 7px; align-items: center; min-width: 0; }
    .wa-input-pill {
      flex: 1; min-width: 0; display: flex; align-items: center; gap: 4px;
      background: #2a3942; border-radius: 999px; padding: 2px 6px 2px 12px;
    }
    .wa-input-pill input {
      flex: 1; min-width: 0; margin: 0; font-size: 15px; padding: 9px 4px;
      background: transparent; border: none; color: #e9edef; outline: none; min-height: 38px;
    }
    .wa-input-pill input::placeholder { color: #8696a0; }
    .wa-mode-icon {
      flex: 0 0 auto; width: 32px; height: 32px; min-height: 32px !important; padding: 0 !important;
      border-radius: 50%; background: transparent; border: none; color: #aebac1; font-size: 15px;
      display: flex; align-items: center; justify-content: center;
    }
    .wa-mode-icon.task-active { background: rgba(250,204,21,0.22); color: #facc15; }
    .wa-send-btn {
      flex: 0 0 auto; width: 44px; height: 44px; min-height: 44px !important; padding: 0 !important;
      border-radius: 50% !important; background: #00a884 !important; color: #0b141a !important;
      font-size: 18px; font-weight: 900; display: flex; align-items: center; justify-content: center;
      box-shadow: 0 2px 6px rgba(0,0,0,0.35); border: none;
    }
    .task-tray {
      display: none; flex-direction: column; gap: 5px; flex-shrink: 0;
      padding: 8px 10px; background: #182229; border-top: 1px solid #2a3942;
      max-height: 112px; overflow-y: auto; max-width: 100%; min-width: 0;
    }
    .task-row {
      display: flex; align-items: center; justify-content: space-between; gap: 6px;
      font-size: 11.5px; padding: 5px 7px; border-radius: 7px; background: #111b21; min-width: 0;
    }
    .task-done-btn {
      flex: 0 0 auto; padding: 2px 8px; font-size: 10px; min-height: 24px; border-radius: 6px;
      background: rgba(0,168,132,0.22); border: 1px solid rgba(0,168,132,0.55); color: #5eead4;
    }

    /* Command Tabs */
    .tabs { display: flex; gap: 8px; flex-wrap: wrap; border-bottom: 1px solid var(--border); padding-bottom: 10px; }
    .tab-btn {
      background: var(--panel-2); border: 1px solid var(--border); color: var(--muted);
      padding: 8px 14px; border-radius: 9px; font-size: 12px; font-weight: 600; cursor: pointer;
    }
    .tab-btn.active { background: rgba(34,211,238,0.14); border-color: var(--cyan); color: var(--text); }
    .tab-pane { display: none; padding-top: 14px; }
    .tab-pane.active { display: block; }

    /* Pitches & Queue */
    .pitch-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; margin-top: 12px; }
    .pitch-card {
      background: #080f20; border: 1.5px solid var(--border); border-radius: 13px; padding: 14px;
      display: flex; flex-direction: column; gap: 8px; cursor: pointer; transition: border-color 0.2s, transform 0.15s;
    }
    .pitch-card:hover { transform: translateY(-2px); border-color: rgba(34,211,238,0.5); }
    .pitch-card.selected { border-color: var(--gold); background: rgba(250,204,21,0.06); box-shadow: 0 0 20px rgba(250,204,21,0.12); }
    .rev-list { display: flex; flex-direction: column; gap: 5px; font-size: 11.5px; }
    .rev-item { background: rgba(15,23,42,0.85); padding: 6px 8px; border-radius: 7px; border-left: 2px solid var(--violet); }
    table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
    th, td { text-align: left; padding: 9px 8px; border-bottom: 1px solid var(--border); }
    th { color: var(--muted); font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.5px; }
    tr.job-row { cursor: pointer; }
    tr.job-row:hover { background: rgba(34,211,238,0.07); }
    .preview-grid { display: grid; grid-template-columns: 260px 1fr; gap: 16px; margin-top: 14px; }
    @media (max-width: 760px) { .preview-grid { grid-template-columns: 1fr; } }
    video { width: 100%; border-radius: 12px; border: 1px solid var(--border); background: #000; }
    pre { background: #070d1c; border: 1px solid var(--border); border-radius: 9px; padding: 10px; font-size: 11.5px; white-space: pre-wrap; max-height: 170px; overflow: auto; }
    label { font-size: 11.5px; color: var(--muted); display: block; margin: 10px 0 4px; }
    input, select { width: 100%; background: #070d1c; color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; font-size: 12.5px; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
    @media (max-width: 760px) { .grid-2 { grid-template-columns: 1fr; } }
    .row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .muted { color: var(--muted); font-size: 12px; }
    .table-wrap { width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }
    .scene-strip { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
    .mobile-jobs { display: none; flex-direction: column; gap: 10px; }
    .m-job-card {
      background: #080f20; border: 1px solid var(--border); border-radius: 12px; padding: 12px;
      display: flex; flex-direction: column; gap: 6px; cursor: pointer;
    }
    .mobile-nav { display: none; }
    .mobile-meeting-cta { display: none; }
    .auth-banner {
      display: none; padding: 10px 14px; border-radius: 10px;
      background: rgba(250,204,21,0.1); border: 1px solid rgba(250,204,21,0.45);
      color: #fef08a; font-size: 12px; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    }
    .auth-banner a { color: #38bdf8; font-weight: 700; text-decoration: underline; }

    /* Mobile App Experience (<= 768px) */
    @media (max-width: 768px) {
      html, body { overflow-x: hidden; max-width: 100vw; }
      header { padding: 10px 12px; padding-top: max(10px, env(safe-area-inset-top)); gap: 8px; }
      .brand h1 { font-size: 14px; }
      .brand .sub { font-size: 10.5px; max-width: 58vw; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .header-controls { width: 100%; justify-content: space-between; gap: 6px; }
      .header-controls #nextMeetingBadge,
      .header-controls #bossInboxBadge,
      .header-controls #meetingBtn { display: none !important; }
      .header-controls #clockBadge { font-size: 10.5px; padding: 4px 8px; }
      .header-controls #authBtn { font-size: 11px; padding: 6px 10px; min-height: 36px; }

      main { padding: 10px 10px calc(86px + env(safe-area-inset-bottom)); gap: 12px; }
      .card { padding: 12px; border-radius: 14px; }

      /* Switch cleanly between mobile views via bottom navigation */
      body[data-mview="office"] #feedCard,
      body[data-mview="office"] #commandDeck { display: none !important; }

      body[data-mview="chat"] #floorCard,
      body[data-mview="chat"] #commandDeck { display: none !important; }
      body[data-mview="chat"] #feedCard { min-height: calc(100vh - 205px); }
      body[data-mview="chat"] .feed-list { max-height: none; min-height: calc(100vh - 295px); }

      body[data-mview="pitches"] .office-layout,
      body[data-mview="queue"] .office-layout,
      body[data-mview="more"] .office-layout { display: none !important; }
      body[data-mview="pitches"] .tabs,
      body[data-mview="queue"] .tabs,
      body[data-mview="more"] .tabs { display: none !important; }

      body[data-mview="pitches"] .tab-pane,
      body[data-mview="queue"] .tab-pane,
      body[data-mview="more"] .tab-pane { display: none !important; }
      body[data-mview="pitches"] #tab-pitches { display: block !important; padding-top: 0; }
      body[data-mview="queue"] #tab-queue { display: block !important; padding-top: 0; }
      body[data-mview="more"] #tab-quick,
      body[data-mview="more"] #tab-settings { display: block !important; }
      body[data-mview="more"] #tab-settings { margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--border); }

      /* Mobile Floorplan & Controls */
      .office-layout { gap: 12px; }
      .floorplan { min-height: 250px; aspect-ratio: 16 / 10.6; }
      .room-tag { font-size: 6.8px; padding: 2px 5px; top: 4px; left: 4px; letter-spacing: 0.4px; }
      .meet-screen, .tv-screen { font-size: 5px; letter-spacing: 0.3px; }
      .worker { width: 38px; }
      .worker-body { width: 24px; height: 16px; }
      .shoulders { width: 22px; height: 11px; }
      .head { width: 15px; height: 15px; font-size: 6px; top: -4px; }
      .worker-name { font-size: 6.5px; padding: 0 3px; }
      .worker-badge { font-size: 7.5px; right: -2px; top: -5px; }
      .speech-bubble { font-size: 7.5px; max-width: 96px; bottom: 30px; padding: 2px 5px; }
      .holo-globe { width: 24px; height: 24px; }
      .boss-status-pill { font-size: 5.5px; padding: 1px 4px; }

      .scene-strip {
        width: 100%; flex-wrap: nowrap; overflow-x: auto; -webkit-overflow-scrolling: touch;
        padding-bottom: 4px; scrollbar-width: none;
      }
      .scene-strip::-webkit-scrollbar { display: none; }
      .scene-strip .sub { display: none; }
      .scene-btn { flex: 0 0 auto; min-height: 36px; padding: 7px 12px; font-size: 12px; }

      .mobile-meeting-cta { display: block; margin-top: 10px; }
      .mobile-meeting-cta button { width: 100%; min-height: 46px; font-size: 13.5px; }

      /* Touch-friendly inputs & cards (16px avoids iOS Safari focus zoom) */
      input, select { font-size: 16px; min-height: 44px; padding: 10px 12px; }
      button { min-height: 42px; font-size: 13px; }
      #batchSelect { width: 100% !important; min-width: 0 !important; }
      #approvePitchesBtn { width: 100%; min-height: 48px; font-size: 14px; }
      .pitch-grid { grid-template-columns: 1fr; }
      .table-wrap { display: none; }
      .mobile-jobs { display: flex; }

      /* Fixed Bottom App Navigation Bar */
      .mobile-nav {
        display: grid; grid-template-columns: repeat(5, 1fr);
        position: fixed; bottom: 0; left: 0; right: 0; z-index: 40;
        background: rgba(6,10,22,0.96); backdrop-filter: blur(14px);
        border-top: 1px solid rgba(34,211,238,0.28);
        padding: 6px 4px calc(6px + env(safe-area-inset-bottom));
        box-shadow: 0 -8px 26px rgba(0,0,0,0.45);
      }
      .mnav-btn {
        background: transparent; border: none; color: #94a3b8;
        padding: 5px 2px; min-height: 48px; border-radius: 10px;
        display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px;
        font-size: 10px; font-weight: 700; position: relative;
      }
      .mnav-btn .ico { font-size: 17px; line-height: 1.1; }
      .mnav-btn.active { color: #22d3ee; background: rgba(34,211,238,0.12); }
      .mnav-badge {
        position: absolute; top: 3px; right: 16%;
        min-width: 16px; height: 16px; border-radius: 99px;
        background: var(--gold); color: #05070f; font-size: 9.5px; font-weight: 900;
        display: none; align-items: center; justify-content: center; padding: 0 4px;
      }
    }

    /* Mobile Pre-Export Review & Google Drive Styles */
    .drive-bar {
      display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
      padding: 10px 12px; margin-bottom: 12px; border-radius: 12px;
      background: linear-gradient(90deg, rgba(16,185,129,0.12), rgba(34,211,238,0.08));
      border: 1px solid rgba(52,211,153,0.38);
      font-size: 12px;
    }
    .review-stage {
      background: #040710; border: 1px solid var(--border); border-radius: 14px;
      padding: 10px; display: flex; flex-direction: column; gap: 8px;
    }
    .review-stage img.preview-anim {
      width: 100%; max-height: 500px; object-fit: contain; border-radius: 10px; background: #000;
    }
    .review-audio { width: 100%; height: 40px; border-radius: 10px; }
    .storyboard-strip {
      display: flex; gap: 6px; overflow-x: auto; padding-bottom: 4px; -webkit-overflow-scrolling: touch;
    }
    .storyboard-thumb {
      width: 68px; height: 120px; object-fit: cover; border-radius: 8px;
      border: 2px solid transparent; flex: 0 0 auto; cursor: pointer; background: #0c1428;
    }
    .storyboard-thumb.active { border-color: var(--cyan); }
    .review-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
    .review-actions button, .review-actions a.btn-link {
      min-height: 40px; display: inline-flex; align-items: center; justify-content: center; gap: 5px;
      text-decoration: none; border-radius: 10px; padding: 8px 13px; font-weight: 700; font-size: 12px;
    }
    a.btn-link {
      background: #172342; color: var(--text); border: 1px solid rgba(34,211,238,0.35);
    }
    .drive-result {
      margin-top: 10px; padding: 10px 12px; border-radius: 10px;
      background: rgba(52,211,153,0.1); border: 1px solid rgba(52,211,153,0.4);
      font-size: 12px; line-height: 1.45; display: none;
    }
  </style>
</head>
<body data-mview="office">
  <header>
    <div class="brand">
      <div id="modeDot" class="pulse-dot"></div>
      <div>
        <h1>ZoomedSecrets HQ</h1>
        <div class="sub" id="officeBanner">Connecting to live agent floor…</div>
      </div>
    </div>
    <div class="row header-controls">
      <span id="clockBadge" class="pill cyan">🕒 --:--:--</span>
      <span id="nextMeetingBadge" class="pill violet">Next 07:30: …</span>
      <span id="bossInboxBadge" class="pill gold">Boss Cabin: 0 waiting</span>
      <button class="secondary" id="authBtn" onclick="handleAuthClick()" style="display:none;">Sign in with Google</button>
      <button class="gold" id="meetingBtn" onclick="startMorningMeeting()">☀ Run 7:30 AM Idea Meeting Now</button>
    </div>
  </header>
  <div style="max-width:1460px;margin:10px auto 0;padding:0 12px;">
    <div id="authBanner" class="auth-banner" role="alert">
      <span id="authBannerText">Sign in with Google to review your private pitches, watch live chat, and manage ZoomedSecrets HQ from mobile or desktop.</span>
      <a id="openStandaloneLink" href="#" target="_blank" rel="noopener noreferrer" style="display:none;">Open in Browser to Sign In</a>
    </div>
  </div>

  <main>
    <section class="office-layout">
      <div class="card" id="floorCard" style="padding:12px;">
        <div class="top-bar" style="margin-bottom:8px;">
          <div class="row">
            <strong style="font-size:13px;">Top-Down Floorplan</strong>
            <span id="sseBadge" class="pill ok">● LIVE</span>
          </div>
          <div class="scene-strip">
            <span class="sub">Send workers:</span>
            <button class="scene-btn" onclick="setScene('living')">🌍 Mixed</button>
            <button class="scene-btn" onclick="setScene('desks')">💻 Office</button>
            <button class="scene-btn" onclick="setScene('meeting_preview')">🤝 Meeting</button>
            <button class="scene-btn" onclick="setScene('lobby')">📺 TV Lobby</button>
            <button class="scene-btn" onclick="setScene('tea')">☕ Tea Area</button>
          </div>
        </div>

        <div class="floorplan" id="floorplan">
          <!-- Room 1: Office Area -->
          <div class="room room-office">
            <div class="room-tag">💻 Office Area • 8 Workstations</div>
          </div>

          <!-- Room 2: Meeting Room -->
          <div class="room room-meeting" id="meetingRoom">
            <div class="room-tag">🤝 Meeting Room • 07:30 Roundtable</div>
          </div>
          <div class="meet-screen">ZOOMEDSECRETS • EARTH BRIEFING</div>
          <div class="holo-globe"></div>

          <!-- Room 3: TV Lobby -->
          <div class="room room-lobby">
            <div class="room-tag">📺 TV Lobby • Lounge</div>
          </div>
          <div class="tv-screen">● ON AIR • ZOOMEDSECRETS</div>

          <!-- Room 4: Boss Cabin -->
          <div class="room room-boss" id="bossRoom" onclick="switchTab('pitches')">
            <div class="room-tag" style="left:50%;transform:translateX(-50%);white-space:nowrap;">👑 Boss Cabin</div>
            <div class="boss-status-pill" id="bossStatusPill">0 cases waiting</div>
          </div>

          <!-- Room 5: Tea Area -->
          <div class="room room-tea">
            <div class="room-tag">☕ Tea Area • Break & Pantry</div>
          </div>
          <!-- Gentle steam over kettle/espresso bar -->
          <div class="steam" style="left:75%;top:64.5%;"></div>
          <div class="steam" style="left:76%;top:64.5%;animation-delay:0.8s;"></div>
          <div class="steam" style="left:82.5%;top:64.5%;animation-delay:0.4s;"></div>

          <!-- Doorway visual openings -->
          <div class="door" style="left:57.5%;top:31%;width:3%;height:11%;"></div>
          <div class="door" style="left:24%;top:56.5%;width:9%;height:5%;"></div>
          <div class="door" style="left:48%;top:56.5%;width:8%;height:5%;"></div>
          <div class="door" style="left:75%;top:56.5%;width:8%;height:5%;"></div>

          <!-- Top-Down Architectural Furniture SVG -->
          <svg class="furn-svg" viewBox="0 0 1000 612" preserveAspectRatio="none">
            <!-- OFFICE AREA DESKS (4x2 facing bays with monitors, keyboards, chairs) -->
            <g id="officeDesksSvg"></g>

            <!-- MEETING ROOM: Oval Conference Table + 8 Chairs + Whiteboard -->
            <rect x="962" y="135" width="9" height="145" rx="3" fill="#e2e8f0" opacity="0.88"/>
            <ellipse cx="790" cy="200" rx="92" ry="52" fill="#1b2a4a" stroke="#22d3ee" stroke-width="2.5" opacity="0.96"/>
            <ellipse cx="790" cy="200" rx="76" ry="38" fill="#14213d" stroke="rgba(192,132,252,0.35)" stroke-width="1"/>
            <!-- 8 Conference Chairs -->
            <g fill="#253659" stroke="#64748b" stroke-width="1.2">
              <circle cx="705" cy="142" r="12"/>
              <circle cx="790" cy="126" r="12"/>
              <circle cx="875" cy="142" r="12"/>
              <circle cx="902" cy="200" r="12"/>
              <circle cx="875" cy="258" r="12"/>
              <circle cx="790" cy="274" r="12"/>
              <circle cx="705" cy="258" r="12"/>
              <circle cx="678" cy="200" r="12"/>
            </g>

            <!-- TV LOBBY: Rug, L-Shape Sectional Sofa, Pillows, Coffee Table, Potted Plants -->
            <rect x="75" y="425" width="290" height="118" rx="14" fill="#23294a" opacity="0.72" stroke="rgba(167,139,250,0.28)" stroke-width="1.5"/>
            <!-- Back Sofa (facing bottom TV) -->
            <rect x="115" y="438" width="215" height="36" rx="10" fill="#3b3f6b" stroke="#818cf8" stroke-width="1.5"/>
            <rect x="122" y="434" width="201" height="12" rx="6" fill="#4f46e5" opacity="0.65"/>
            <!-- Side Sofa Arm -->
            <rect x="85" y="458" width="34" height="72" rx="10" fill="#3b3f6b" stroke="#818cf8" stroke-width="1.5"/>
            <!-- Throw Pillows -->
            <rect x="135" y="446" width="18" height="14" rx="4" fill="#22d3ee" opacity="0.75"/>
            <rect x="292" y="446" width="18" height="14" rx="4" fill="#f472b6" opacity="0.75"/>
            <!-- Glass Coffee Table -->
            <rect x="165" y="492" width="110" height="34" rx="7" fill="rgba(56,189,248,0.14)" stroke="#67e8f9" stroke-width="1.5"/>
            <circle cx="195" cy="509" r="5" fill="#fbbf24" opacity="0.7"/>
            <rect x="225" y="502" width="24" height="14" rx="2" fill="#e2e8f0" opacity="0.5"/>
            <!-- Corner Lobby Plants -->
            <circle cx="48" cy="408" r="14" fill="#14532d"/><circle cx="48" cy="408" r="9" fill="#22c55e" opacity="0.82"/>
            <circle cx="390" cy="408" r="13" fill="#14532d"/><circle cx="390" cy="408" r="8" fill="#16a34a" opacity="0.82"/>

            <!-- BOSS CABIN: Executive Rug, Gold-Trimmed Desk, Chair -->
            <rect x="462" y="432" width="116" height="106" rx="10" fill="#241f36" stroke="rgba(250,204,21,0.28)" stroke-width="1.2"/>
            <rect x="474" y="486" width="92" height="34" rx="6" fill="#2f2419" stroke="#facc15" stroke-width="2"/>
            <rect x="502" y="493" width="36" height="16" rx="2" fill="#0f172a" stroke="#38bdf8" stroke-width="1"/>
            <!-- Boss Executive Chair -->
            <circle cx="520" cy="536" r="12" fill="#3f2d14" stroke="#facc15" stroke-width="1.5"/>

            <!-- TEA AREA: Kitchen Counter, Fridge, Sink, Espresso Machine, Round Cafe Table + Chairs -->
            <!-- Top Counter -->
            <rect x="645" y="395" width="310" height="36" rx="5" fill="#334155" stroke="#64748b" stroke-width="1.5"/>
            <!-- Mini Fridge -->
            <rect x="650" y="399" width="44" height="28" rx="4" fill="#94a3b8" stroke="#cbd5e1" stroke-width="1.2"/>
            <text x="672" y="416" font-size="8" font-weight="700" fill="#0f172a" text-anchor="middle">FRIDGE</text>
            <!-- Sink -->
            <rect x="890" y="401" width="46" height="24" rx="4" fill="#0f172a" stroke="#38bdf8" stroke-width="1.2"/>
            <circle cx="913" cy="413" r="3" fill="#38bdf8"/>
            <!-- Tea Kettle & Espresso Machine -->
            <rect x="735" y="400" width="38" height="24" rx="4" fill="#1e293b" stroke="#f59e0b" stroke-width="1.5"/>
            <circle cx="754" cy="412" r="5" fill="#fbbf24"/>
            <rect x="808" y="401" width="36" height="22" rx="4" fill="#1e293b" stroke="#22d3ee" stroke-width="1.5"/>
            <circle cx="826" cy="412" r="4" fill="#67e8f9"/>
            <!-- Round Wooden Cafe Table + 4 Chairs + Teacups -->
            <circle cx="805" cy="500" r="38" fill="#5c4028" stroke="#d97706" stroke-width="2"/>
            <circle cx="793" cy="492" r="5" fill="#f8fafc"/><circle cx="793" cy="492" r="2.8" fill="#92400e"/>
            <circle cx="818" cy="505" r="5" fill="#f8fafc"/><circle cx="818" cy="505" r="2.8" fill="#92400e"/>
            <g fill="#475569" stroke="#94a3b8" stroke-width="1">
              <circle cx="805" cy="448" r="10"/>
              <circle cx="805" cy="552" r="10"/>
              <circle cx="752" cy="500" r="10"/>
              <circle cx="858" cy="500" r="10"/>
            </g>
            <!-- Pantry Plant -->
            <circle cx="950" cy="555" r="14" fill="#14532d"/><circle cx="950" cy="555" r="9" fill="#22c55e" opacity="0.85"/>
            <!-- Office Window Plants -->
            <circle cx="48" cy="52" r="13" fill="#14532d"/><circle cx="48" cy="52" r="8" fill="#22c55e" opacity="0.85"/>
            <circle cx="552" cy="52" r="13" fill="#14532d"/><circle cx="552" cy="52" r="8" fill="#16a34a" opacity="0.85"/>
          </svg>

          <!-- Moving Top-Down Worker Avatars + Handoff Packets -->
          <div id="workersLayer"></div>
          <div id="packetsLayer"></div>
        </div>
        <div class="mobile-meeting-cta">
          <button class="gold" onclick="startMorningMeeting()">☀ Run 7:30 AM Idea Meeting Now</button>
        </div>
      </div>

      <!-- WhatsApp-style Team Chat -->
      <div class="card feed-panel" id="feedCard">
        <div class="wa-header">
          <div style="display:flex;align-items:center;gap:10px;min-width:0;">
            <div class="wa-avatar">ZS</div>
            <div style="min-width:0;">
              <div class="wa-title">ZoomedSecrets Crew</div>
              <div class="wa-sub"><span id="llmBadge">● AI Live</span> • 8 agents online</div>
            </div>
          </div>
          <div style="display:flex;gap:6px;align-items:center;flex-shrink:0;">
            <button type="button" class="wa-task-toggle" id="taskToggleBtn" onclick="toggleTaskTray()" style="display:none;">📋 Tasks</button>
            <span id="feedCount" style="display:none;">0 msgs</span>
          </div>
        </div>
        <div id="meetingFeed" class="feed-list">
          <div class="wa-date-pill">Today</div>
          <div class="muted" style="text-align:center;">Say hi to the crew or ask for new ideas!</div>
        </div>
        <div id="taskTray" class="task-tray"></div>
        <div class="chat-composer">
          <div class="chip-strip" id="chatTargetStrip">
            <button class="chip-btn active" data-target="auto" onclick="setChatTarget('auto')">Team</button>
            <button class="chip-btn" data-target="TrendScoutAgent" onclick="setChatTarget('TrendScoutAgent')">@Scout</button>
            <button class="chip-btn" data-target="ScriptwriterAgent" onclick="setChatTarget('ScriptwriterAgent')">@Script</button>
            <button class="chip-btn" data-target="GrowthSEOAgent" onclick="setChatTarget('GrowthSEOAgent')">@SEO</button>
            <button class="chip-btn" data-target="VoiceoverAgent" onclick="setChatTarget('VoiceoverAgent')">@Voice</button>
            <button class="chip-btn" data-target="VisualProducerAgent" onclick="setChatTarget('VisualProducerAgent')">@Visuals</button>
            <button class="chip-btn" data-target="VideoEditorAgent" onclick="setChatTarget('VideoEditorAgent')">@Editor</button>
            <button class="chip-btn" data-target="QualityReviewAgent" onclick="setChatTarget('QualityReviewAgent')">@QA</button>
            <button class="chip-btn" data-target="PublisherAgent" onclick="setChatTarget('PublisherAgent')">@Publish</button>
          </div>
          <form class="chat-input-row" onsubmit="event.preventDefault(); sendBossChat();">
            <div class="wa-input-pill">
              <input id="chatInput" placeholder="Message" autocomplete="off" />
              <button type="button" id="modeAskBtn" style="display:none;" onclick="setChatMode('question')">Chat</button>
              <button type="button" id="modeTaskBtn" class="wa-mode-icon" title="Toggle Task mode" onclick="setChatMode(chatMode === 'task' ? 'question' : 'task')">📋</button>
            </div>
            <button type="submit" id="chatSendBtn" class="wa-send-btn" aria-label="Send">➤</button>
          </form>
        </div>
      </div>
    </section>

    <!-- Command Deck Tabs -->
    <section class="card" id="commandDeck">
      <div class="tabs">
        <button class="tab-btn active" data-tab="pitches" onclick="switchTab('pitches')">📥 Morning Pitches (Boss Inbox)</button>
        <button class="tab-btn" data-tab="queue" onclick="switchTab('queue')">🎬 Production Queue & Preview</button>
        <button class="tab-btn" data-tab="quick" onclick="switchTab('quick')">⚡ Direct Short Run</button>
        <button class="tab-btn" data-tab="settings" onclick="switchTab('settings')">⚙ Schedule & Channel Config</button>
      </div>

      <!-- Tab 1: Boss Inbox -->
      <div id="tab-pitches" class="tab-pane active">
        <div class="top-bar">
          <div>
            <strong style="font-size:15px;">Daily Submitted Cases — Choose What Proceeds</strong>
            <div class="muted">Agents debate fresh Google Earth secrets daily at <strong id="lblPitchTime">07:30</strong> (<span id="lblTz">Asia/Colombo</span>) and wait at the Boss Cabin before producing.</div>
          </div>
          <div class="row" style="width:100%;max-width:560px;">
            <select id="batchSelect" style="flex:1;min-width:220px;" onchange="renderSelectedBatch()"></select>
            <button class="gold" id="approvePitchesBtn" onclick="approveSelectedPitches()">✓ Approve Selected → Produce Shorts</button>
          </div>
        </div>
        <div id="batchMeta" class="muted" style="margin-top:8px;"></div>
        <div id="pitchGrid" class="pitch-grid"></div>
      </div>

      <!-- Tab 2: Production Queue & Mobile Review -->
      <div id="tab-queue" class="tab-pane">
        <div class="drive-bar" id="driveBar">
          <div>
            <strong style="color:#34d399;">☁ Google Drive Export Folder Linked</strong>
            <div class="muted" id="driveBarSub">ZoomedSecrets Exports — review each video on mobile before approving export.</div>
          </div>
          <a id="driveHeaderLink" class="btn-link" href="https://drive.google.com/drive/folders/1fW6vNvT1ENm8lplc4fPU_yrQzYKKkO-E" target="_blank" rel="noopener">Open Drive Folder ↗</a>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Job ID</th><th>Title</th><th>QA</th><th>Status</th><th>Publish</th><th>Created</th></tr></thead>
            <tbody id="jobsBody"></tbody>
          </table>
        </div>
        <div id="mobileJobsList" class="mobile-jobs"></div>
        <div id="jobDetail" style="display:none;margin-top:16px;padding-top:14px;border-top:1px solid var(--border);">
          <div class="top-bar">
            <div><h3 id="detailTitle" style="margin:0;font-size:15px;"></h3><div id="detailMeta" class="muted"></div></div>
            <div class="review-actions">
              <button class="gold" id="exportDriveBtn" onclick="exportJobToDrive()">✓ Approve &amp; Export to Drive</button>
              <button class="danger" onclick="setJobStatus('rejected')">✕ Reject / Revise</button>
            </div>
          </div>
          <div id="driveResultBox" class="drive-result"></div>
          <div class="preview-grid">
            <div class="review-stage">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
                <span class="pill cyan" id="previewModePill">Mobile Review Preview</span>
                <span class="muted" id="previewDurationTxt" style="font-size:11px;"></span>
              </div>
              <video id="detailVideo" controls playsinline style="display:none;"></video>
              <img id="detailThumb" class="preview-anim" style="display:none;" alt="Short visual preview" />
              <div id="previewEmptyMsg" class="muted" style="display:none;padding:18px 8px;text-align:center;">
                Script, SEO, and QA summary are synced. Render or generate media on this device to play video/audio preview here.
              </div>
              <audio id="detailAudio" class="review-audio" controls preload="metadata" style="display:none;"></audio>
              <div id="storyboardStrip" class="storyboard-strip" style="display:none;"></div>
              <div id="detailLinks" class="review-actions"></div>
            </div>
            <div>
              <div class="muted"><strong>SEO Description, Coordinates &amp; Tags</strong></div><pre id="detailSeo"></pre>
              <div class="muted"><strong>QA Scorecard</strong></div><pre id="detailQa"></pre>
              <div class="muted"><strong>Agent Handoff Trace</strong></div><pre id="detailEvents"></pre>
            </div>
          </div>
        </div>
      </div>

      <!-- Tab 3: Direct Short Run -->
      <div id="tab-quick" class="tab-pane">
        <div class="muted">Dispatch all 8 workers directly to the Office Area to build a Short immediately.</div>
        <div class="grid-2" style="margin-top:8px;">
          <div><label>Custom Topic (optional)</label><input id="directTopic" placeholder="e.g. Point Nemo: The Loneliest Spot on Planet Earth" /></div>
          <div class="row" style="align-items:flex-end;">
            <div style="flex:1"><label>Upload Mode</label><select id="directDryRun"><option value="true">Review Bundle (Approve Before Export)</option><option value="false">Live YouTube Upload</option></select></div>
            <div style="flex:1"><label>Privacy</label><select id="directPrivacy"><option value="private">Private</option><option value="unlisted">Unlisted</option><option value="public">Public</option></select></div>
          </div>
        </div>
        <div class="row" style="margin-top:12px;"><button onclick="runDirectShort()">▶ Launch Full 8-Agent Crew</button><span id="directMsg" class="muted"></span></div>
      </div>

      <!-- Tab 4: Settings -->
      <div id="tab-settings" class="tab-pane">
        <div class="grid-2">
          <div>
            <label>Channel Name</label><input id="cfgName" />
            <label>Handle</label><input id="cfgHandle" />
            <label>Niche</label><input id="cfgNiche" />
            <label>CTA Style</label><input id="cfgCta" />
            <label>Google Drive Export Folder ID</label><input id="cfgDriveFolderId" placeholder="1fW6vNvT1ENm8lplc4fPU_yrQzYKKkO-E" />
          </div>
          <div>
            <label>Timezone (e.g. Asia/Colombo)</label><input id="cfgTz" />
            <label>Daily Morning Pitch Time (HH:MM, 24h)</label><input id="cfgPitchTime" placeholder="07:30" />
            <label>Cases Pitched Every Morning</label><input id="cfgPitchCount" type="number" min="2" max="8" />
            <label>Auto-run Morning Meeting Daily</label><select id="cfgAutoMeeting"><option value="true">Enabled</option><option value="false">Paused</option></select>
            <div style="margin-top:14px;display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
              <span class="pill ok" id="cfgDriveStatusPill">☁ Drive Linked</span>
              <a id="cfgDriveOpenLink" class="btn-link" style="padding:5px 10px;font-size:11px;text-decoration:none;border-radius:99px;" href="https://drive.google.com/drive/folders/1fW6vNvT1ENm8lplc4fPU_yrQzYKKkO-E" target="_blank" rel="noopener">Open ZoomedSecrets Exports ↗</a>
            </div>
          </div>
        </div>
        <div class="row" style="margin-top:14px;"><button class="secondary" onclick="saveConfig()">Save Office & Channel Config</button><span id="cfgStatus" class="muted"></span></div>
      </div>
    </section>
  </main>

  <script>
    const AGENT_COLORS = {
      TrendScoutAgent: '#22d3ee', ScriptwriterAgent: '#a78bfa', GrowthSEOAgent: '#34d399',
      VoiceoverAgent: '#f472b6', VisualProducerAgent: '#38bdf8', VideoEditorAgent: '#fb923c',
      QualityReviewAgent: '#facc15', PublisherAgent: '#f43f5e'
    };
    const STATUS_ICON = {
      working: '💻', discussing: '💬', break: '☕', watching_tv: '📺', waiting_for_boss: '📋', done: '✅', error: '⚠️'
    };
    let workersInitialized = false;
    let batches = [];
    let selectedPitchIds = new Set();
    let currentJobId = null;
    let lastHandoffKey = '';
    let tzName = 'Asia/Colombo';
    let pitchTimeStr = '07:30';

    function setMobileView(view) {
      document.body.dataset.mview = view;
      document.querySelectorAll('.mnav-btn').forEach(b => b.classList.toggle('active', b.dataset.mview === view));
      if (view === 'pitches') switchTab('pitches', true);
      else if (view === 'queue') switchTab('queue', true);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    function switchTab(name, fromMobile = false) {
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
      document.querySelectorAll('.tab-pane').forEach(p => p.classList.toggle('active', p.id === 'tab-' + name));
      if (!fromMobile && window.innerWidth <= 768) {
        const mView = (name === 'quick' || name === 'settings') ? 'more' : name;
        document.body.dataset.mview = mView;
        document.querySelectorAll('.mnav-btn').forEach(b => b.classList.toggle('active', b.dataset.mview === mView));
      }
    }

    function updateClock() {
      try {
        const now = new Date();
        const fmt = new Intl.DateTimeFormat('en-GB', { timeZone: tzName, hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false }).format(now);
        document.getElementById('clockBadge').textContent = `🕒 ${fmt} (${tzName})`;
        const parts = new Intl.DateTimeFormat('en-GB', { timeZone: tzName, hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(now);
        const hh = parseInt(parts.find(p => p.type === 'hour').value, 10);
        const mm = parseInt(parts.find(p => p.type === 'minute').value, 10);
        const [th, tm] = pitchTimeStr.split(':').map(x => parseInt(x, 10) || 0);
        let diff = (th * 60 + tm) - (hh * 60 + mm);
        if (diff <= 0) diff += 1440;
        document.getElementById('nextMeetingBadge').textContent = `Next ${pitchTimeStr}: ${Math.floor(diff/60)}h ${diff%60}m`;
      } catch (e) {}
    }

    function drawOfficeDesks(agents) {
      const g = document.getElementById('officeDesksSvg');
      let svg = '';
      agents.forEach(a => {
        const cx = a.desk_x * 10;
        const cy = a.desk_y * 6.12;
        const monY = cy - 48;
        // Desk surface + dual glowing monitors + keyboard + swivel chair aligned under worker avatar
        svg += `
          <rect x="${cx - 44}" y="${monY}" width="88" height="34" rx="6" fill="#273449" stroke="${a.color}" stroke-opacity="0.45" stroke-width="1.4"/>
          <rect x="${cx - 32}" y="${monY + 5}" width="29" height="8" rx="2" fill="#0b1224" stroke="${a.color}" stroke-width="1"/>
          <rect x="${cx + 3}" y="${monY + 5}" width="29" height="8" rx="2" fill="#0b1224" stroke="${a.color}" stroke-width="1"/>
          <rect x="${cx - 16}" y="${monY + 19}" width="32" height="7" rx="2" fill="#475569"/>
          <circle cx="${cx + 25}" cy="${monY + 22}" r="2.5" fill="#94a3b8"/>
          <circle cx="${cx}" cy="${cy}" r="15" fill="#1e293b" stroke="rgba(148,163,184,0.35)" stroke-width="1.1"/>
        `;
      });
      g.innerHTML = svg;
    }

    function initWorkers(agents) {
      drawOfficeDesks(agents);
      const layer = document.getElementById('workersLayer');
      layer.innerHTML = '';
      agents.forEach(a => {
        const el = document.createElement('div');
        el.className = 'worker';
        el.id = 'wk-' + a.id;
        el.style.left = a.x + '%';
        el.style.top = a.y + '%';
        el.style.setProperty('--wcolor', a.color);
        el.innerHTML = `
          <div class="speech-bubble" id="bub-${a.id}" style="display:none;"></div>
          <div class="worker-body">
            <div class="shoulders"></div>
            <div class="head">${a.mono || a.short.slice(0,2).toUpperCase()}</div>
            <div class="worker-badge" id="bdg-${a.id}"></div>
          </div>
          <div class="worker-name">${a.short}</div>
        `;
        layer.appendChild(el);
      });
      workersInitialized = true;
    }

    function spawnPacket(fromAgent, toAgent) {
      const layer = document.getElementById('packetsLayer');
      const orb = document.createElement('div');
      orb.className = 'packet-orb';
      orb.style.left = fromAgent.x + '%';
      orb.style.top = fromAgent.y + '%';
      layer.appendChild(orb);
      requestAnimationFrame(() => { orb.style.left = toAgent.x + '%'; orb.style.top = toAgent.y + '%'; });
      setTimeout(() => { orb.style.opacity = '0'; setTimeout(() => orb.remove(), 300); }, 950);
    }

    function applyOfficeState(snap) {
      if (!snap || !snap.agents) return;
      if (!workersInitialized) initWorkers(snap.agents);

      document.getElementById('officeBanner').textContent = snap.banner || 'Live';
      document.getElementById('modeDot').className = 'pulse-dot ' + (snap.mode || 'idle');
      document.getElementById('meetingRoom').classList.toggle('active', snap.mode === 'meeting');

      const pending = snap.pending_batches_count || 0;
      document.getElementById('bossRoom').classList.toggle('waiting', pending > 0);
      document.getElementById('bossStatusPill').textContent = pending > 0 ? `${pending} pitch batch(es) waiting!` : 'Inbox clear';
      document.getElementById('bossInboxBadge').textContent = `Boss Cabin: ${pending} waiting`;
      const mBadge = document.getElementById('mPitchBadge');
      if (mBadge) {
        mBadge.style.display = pending > 0 ? 'flex' : 'none';
        mBadge.textContent = String(pending);
      }
      document.getElementById('meetingBtn').disabled = snap.mode === 'meeting' || snap.mode === 'producing';

      const byId = {};
      snap.agents.forEach(a => {
        byId[a.id] = a;
        const el = document.getElementById('wk-' + a.id);
        if (!el) return;
        el.style.left = a.x + '%';
        el.style.top = a.y + '%';
        el.className = 'worker ' + a.status;
        el.title = `${a.id} (${a.role}) — ${a.current_task || a.status}`;
        document.getElementById('bdg-' + a.id).textContent = STATUS_ICON[a.status] || '';
        const bub = document.getElementById('bub-' + a.id);
        if (a.bubble) { bub.style.display = 'block'; bub.textContent = a.bubble; }
        else { bub.style.display = 'none'; }
      });

      if (snap.handoffs && snap.handoffs.length) {
        const last = snap.handoffs[snap.handoffs.length - 1];
        const key = `${last.from_agent}-${last.to_agent}-${last.timestamp}`;
        if (key !== lastHandoffKey && byId[last.from_agent] && byId[last.to_agent]) {
          lastHandoffKey = key;
          spawnPacket(byId[last.from_agent], byId[last.to_agent]);
        }
      }

      if (Array.isArray(snap.meeting_feed) && snap.meeting_feed.length) {
        renderMeetingFeed(snap.meeting_feed);
      }
    }

    const AGENT_SHORT_MONO = {
      TrendScoutAgent: 'TS', ScriptwriterAgent: 'SW', GrowthSEOAgent: 'SE',
      VoiceoverAgent: 'VO', VisualProducerAgent: 'VP', VideoEditorAgent: 'VE',
      QualityReviewAgent: 'QA', PublisherAgent: 'PB', Boss: '👑'
    };
    let chatTarget = 'auto';
    let chatMode = 'question';

    function setChatTarget(target) {
      chatTarget = target;
      document.querySelectorAll('#chatTargetStrip .chip-btn').forEach(b => b.classList.toggle('active', b.dataset.target === target));
    }

    function setChatMode(mode) {
      chatMode = mode;
      document.getElementById('modeAskBtn').classList.toggle('active', mode === 'question');
      document.getElementById('modeTaskBtn').classList.toggle('task-active', mode === 'task');
      document.getElementById('chatInput').placeholder =
        mode === 'task' ? 'Describe the task (e.g. create short about Point Nemo)' : 'Message your agents…';
    }

    function quickFill(text, mode) {
      setChatMode(mode);
      const inp = document.getElementById('chatInput');
      inp.value = text;
      inp.focus();
    }

    let taskTrayOpen = false;

    function toggleTaskTray() {
      taskTrayOpen = !taskTrayOpen;
      const tray = document.getElementById('taskTray');
      if (tray) tray.style.display = taskTrayOpen ? 'flex' : 'none';
    }

    function formatLocalTime(iso) {
      if (!iso) return '';
      try {
        const d = new Date(iso);
        if (Number.isNaN(d.getTime())) return String(iso).slice(11, 16);
        return new Intl.DateTimeFormat('en-GB', {
          timeZone: tzName || 'Asia/Colombo',
          hour: '2-digit',
          minute: '2-digit',
          hour12: false,
        }).format(d);
      } catch (e) {
        return String(iso).slice(11, 16);
      }
    }

    function formatChatText(raw) {
      let safe = escapeHtml(String(raw || ''));
      safe = safe.replace(/`([^`]+)`/g, '<code>$1</code>');
      safe = safe.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
      return safe;
    }

    function renderMeetingFeed(msgs) {
      const feed = document.getElementById('meetingFeed');
      const countEl = document.getElementById('feedCount');
      const raw = Array.isArray(msgs) ? msgs.slice() : [];
      // Always display oldest -> newest (Boss message above Agent reply for same-second messages)
      const list = raw.sort((a, b) => {
        const ta = String(a.timestamp || '');
        const tb = String(b.timestamp || '');
        if (ta !== tb) return ta.localeCompare(tb);
        const ra = (a.sender_role === 'boss' || a.agent_id === 'Boss') ? 0 : 1;
        const rb = (b.sender_role === 'boss' || b.agent_id === 'Boss') ? 0 : 1;
        if (ra !== rb) return ra - rb;
        return String(a.msg_id || '').localeCompare(String(b.msg_id || ''));
      });
      if (countEl) countEl.textContent = `${list.length} msgs`;
      if (!list.length) {
        if (window.__authRequired && !window.__fbUser) {
          feed.innerHTML = '<div class="wa-date-pill">Today</div><div class="muted" style="text-align:center;">Sign in with Google above to chat with your crew.</div>';
        } else {
          feed.innerHTML = '<div class="wa-date-pill">Today</div><div class="muted" style="text-align:center;">Say hi to the crew or ask for new ideas!</div>';
        }
        return;
      }
      feed.innerHTML = '<div class="wa-date-pill">Today</div>' + list.map(m => {
        const isBoss = m.sender_role === 'boss' || m.agent_id === 'Boss';
        const col = AGENT_COLORS[m.agent_id] || '#53bdeb';
        const name = (m.agent_id || 'Agent').replace('Agent', '');
        const topicTag = m.pitch_title ? `<div class="wa-topic">${escapeHtml(m.pitch_title)}</div>` : '';
        const tStr = formatLocalTime(m.timestamp);
        const ticks = isBoss ? '<span class="wa-ticks">✓✓</span>' : '';
        return `
          <div class="msg ${isBoss ? 'boss-msg' : ''}">
            ${isBoss ? '' : `<div class="wa-sender" style="color:${col};">${escapeHtml(name)}</div>`}
            ${topicTag}
            <div class="wa-body">${formatChatText(m.message)}</div>
            <div class="wa-meta"><span>${tStr}</span>${ticks}</div>
          </div>
        `;
      }).join('');
      requestAnimationFrame(() => { feed.scrollTop = feed.scrollHeight; });
    }
    window.__renderMeetingFeed = renderMeetingFeed;

    function renderManualTasks(tasks) {
      const tray = document.getElementById('taskTray');
      const toggleBtn = document.getElementById('taskToggleBtn');
      const active = (Array.isArray(tasks) ? tasks : []).filter(t => t.status !== 'cancelled').slice(0, 6);
      if (!active.length) {
        if (toggleBtn) toggleBtn.style.display = 'none';
        tray.style.display = 'none';
        tray.innerHTML = '';
        return;
      }
      const openCount = active.filter(t => t.status !== 'done').length;
      if (toggleBtn) {
        toggleBtn.style.display = 'inline-flex';
        toggleBtn.textContent = openCount > 0 ? `📋 ${openCount} open` : '📋 Tasks';
      }
      tray.style.display = taskTrayOpen ? 'flex' : 'none';
      tray.innerHTML = active.map(t => {
        const isDone = t.status === 'done';
        const who = (t.assigned_agent || '').replace('Agent', '');
        return `
          <div class="task-row">
            <div style="min-width:0;flex:1;">
              <strong style="color:${AGENT_COLORS[t.assigned_agent]||'#22d3ee'}">${escapeHtml(who)}</strong>:
              <span style="${isDone ? 'text-decoration:line-through;opacity:0.65;' : ''}">${escapeHtml(t.instruction)}</span>
            </div>
            ${isDone
              ? '<span style="color:#00a884;font-size:10px;font-weight:700;">✓</span>'
              : `<button class="task-done-btn" onclick="markTaskStatus('${t.task_id}','done')">Done</button>`}
          </div>
        `;
      }).join('');
    }
    window.__renderManualTasks = renderManualTasks;

    async function loadMeetingFeed() {
      if (window.__authRequired && !window.__fbUser) {
        renderMeetingFeed([]);
        renderManualTasks([]);
        return;
      }
      const res = await authFetch('/api/office/feed');
      if (!res.ok) return;
      const data = await res.json();
      if (Array.isArray(data.meeting_feed) && data.meeting_feed.length) {
        renderMeetingFeed(data.meeting_feed);
      }
      if (Array.isArray(data.tasks)) {
        renderManualTasks(data.tasks);
      }
      const badge = document.getElementById('llmBadge');
      if (badge && typeof data.llm_live === 'boolean') {
        if (data.llm_live) {
          badge.style.color = '#00a884';
          badge.textContent = '● AI Live';
        } else {
          badge.style.color = '#facc15';
          badge.textContent = '● Basic Mode';
        }
      }
    }
    window.__loadMeetingFeed = loadMeetingFeed;

    async function sendBossChat() {
      if (!(await ensureSignedIn())) return;
      const inp = document.getElementById('chatInput');
      const btn = document.getElementById('chatSendBtn');
      const feed = document.getElementById('meetingFeed');
      const text = inp.value.trim();
      if (!text) return;
      btn.disabled = true;
      btn.textContent = '…';
      // Show subtle optimistic typing indicator so chat feels alive while the agent thinks
      const typing = document.createElement('div');
      typing.id = 'typingBubble';
      typing.className = 'msg';
      typing.style.cssText = 'opacity:0.8;color:#8696a0;font-style:italic;';
      typing.textContent = 'typing…';
      if (feed) { feed.appendChild(typing); feed.scrollTop = feed.scrollHeight; }
      try {
        const res = await authFetch('/api/chat/send', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: text, target_agent: chatTarget, mode: chatMode }),
        });
        if (!res.ok) {
          const e = await res.json().catch(() => ({}));
          alert(e.detail || 'Could not send message.');
          return;
        }
        inp.value = '';
        if (chatMode === 'task') setChatMode('question');
        await loadMeetingFeed();
        if (window.innerWidth <= 768) setMobileView('chat');
      } finally {
        const oldTyping = document.getElementById('typingBubble');
        if (oldTyping) oldTyping.remove();
        btn.disabled = false;
        btn.textContent = '➤';
      }
    }

    async function markTaskStatus(taskId, status) {
      if (!(await ensureSignedIn())) return;
      const res = await authFetch(`/api/tasks/${taskId}/status/${status}`, { method: 'POST' });
      if (res.ok) await loadMeetingFeed();
    }

    async function authFetch(url, options = {}) {
      const headers = new Headers(options.headers || {});
      if (window.__fbGetToken) {
        const token = await window.__fbGetToken();
        if (token) headers.set('Authorization', `Bearer ${token}`);
      }
      return fetch(url, { ...options, headers });
    }

    async function ensureSignedIn() {
      if (!window.__authRequired) return true;
      if (window.__fbUser) return true;
      if (window.__fbSignIn) return await window.__fbSignIn();
      return false;
    }

    window.handleAuthClick = async () => {
      if (window.__fbUser && window.__fbSignOut) {
        await window.__fbSignOut();
      } else if (window.__fbSignIn) {
        await window.__fbSignIn();
      }
    };

    async function setScene(scene) {
      if (!(await ensureSignedIn())) return;
      await authFetch(`/api/office/scene/${scene}`, { method: 'POST' });
    }

    let activeEventSource = null;
    function connectSSE(token = '') {
      const badge = document.getElementById('sseBadge');
      if (activeEventSource) {
        try { activeEventSource.close(); } catch (e) {}
        activeEventSource = null;
      }
      try {
        const qs = token ? `?token=${encodeURIComponent(token)}` : '';
        const es = new EventSource(`/api/office/stream${qs}`);
        activeEventSource = es;
        es.onopen = () => { badge.textContent = '● LIVE'; badge.className = 'pill ok'; };
        es.onmessage = (ev) => applyOfficeState(JSON.parse(ev.data));
        es.onerror = () => { badge.textContent = '● SYNC'; badge.className = 'pill gold'; };
      } catch (e) {
        setInterval(async () => applyOfficeState(await (await authFetch('/api/office/state')).json()), 2000);
      }
    }
    window.__connectSSE = connectSSE;

    function renderBatchesList(list) {
      batches = list || [];
      const sel = document.getElementById('batchSelect');
      const prev = sel.value;
      if (!batches.length) {
        sel.innerHTML = '<option value="">No morning pitch batches yet</option>';
        document.getElementById('pitchGrid').innerHTML = '<div class="muted" style="margin-top:10px;">Click <strong>Run 7:30 AM Idea Meeting Now</strong> above to watch your crew debate in the Meeting Room!</div>';
        document.getElementById('approvePitchesBtn').disabled = true;
        return;
      }
      sel.innerHTML = batches.map(b => `<option value="${b.batch_id}">${b.scheduled_for} — ${b.status} (${(b.pitches||[]).length} cases)</option>`).join('');
      if (prev && batches.some(b => b.batch_id === prev)) sel.value = prev;
      renderSelectedBatch();
    }
    window.__renderBatchesList = renderBatchesList;

    async function loadBatches() {
      if (window.__authRequired && !window.__fbUser) {
        document.getElementById('pitchGrid').innerHTML = '<div class="muted" style="margin-top:10px;">Sign in with Google above to view your daily submitted cases and approve production.</div>';
        document.getElementById('approvePitchesBtn').disabled = true;
        return;
      }
      const res = await authFetch('/api/pitches');
      if (!res.ok) return;
      const data = await res.json();
      renderBatchesList(data.batches || []);
    }
    window.__loadBatches = loadBatches;

    function renderSelectedBatch() {
      const id = document.getElementById('batchSelect').value;
      const batch = batches.find(b => b.batch_id === id);
      const grid = document.getElementById('pitchGrid');
      const btn = document.getElementById('approvePitchesBtn');
      if (!batch) { grid.innerHTML = ''; btn.disabled = true; return; }
      const canSelect = batch.status === 'awaiting_selection';
      btn.disabled = !canSelect;
      if (canSelect && selectedPitchIds.size === 0 && batch.pitches.length) selectedPitchIds.add(batch.pitches[0].pitch_id);
      const selList = canSelect ? Array.from(selectedPitchIds) : (batch.selected_ids || []);
      document.getElementById('batchMeta').textContent = `Batch ${batch.batch_id} • Status: ${batch.status} • Ready to produce: ${selList.join(', ') || 'none selected'}`;
      if (Array.isArray(batch.discussion) && batch.discussion.length) {
        renderMeetingFeed(batch.discussion);
      }

      grid.innerHTML = (batch.pitches || []).map(p => {
        const isSel = canSelect ? selectedPitchIds.has(p.pitch_id) : (batch.selected_ids || []).includes(p.pitch_id);
        const coords = (p.metadata && p.metadata.coordinates_label) ? `📍 ${p.metadata.coordinates_label}` : '🌍 Earth Secret';
        const region = (p.metadata && p.metadata.region) ? ` • ${p.metadata.region}` : '';
        const reviews = (p.reviews || []).map(r => `<div class="rev-item" style="border-left-color:${AGENT_COLORS[r.agent_id]||'#c084fc'}"><strong>${r.agent_id.replace('Agent','')}</strong> (${r.score}/100): ${escapeHtml(r.comment)}</div>`).join('');
        return `
          <div class="pitch-card ${isSel ? 'selected' : ''}" onclick="${canSelect ? `togglePitch('${p.pitch_id}')` : ''}">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <span class="pill ${p.recommended ? 'ok' : 'cyan'}">${p.pitch_id} • Consensus ${p.consensus_score}/100</span>
              <span class="pill ${isSel ? 'gold' : ''}">${isSel ? '✓ SELECTED' : (canSelect ? 'Tap to select' : 'Not picked')}</span>
            </div>
            <div style="font-weight:700;font-size:14.5px;">${escapeHtml(p.title)}</div>
            <div class="sub">${escapeHtml(coords + region)}</div>
            <div class="muted" style="font-size:12px;">"${escapeHtml(p.hook_idea)}"</div>
            <div class="rev-list">${reviews}</div>
          </div>
        `;
      }).join('');
    }

    function togglePitch(pitchId) {
      if (selectedPitchIds.has(pitchId)) selectedPitchIds.delete(pitchId);
      else selectedPitchIds.add(pitchId);
      renderSelectedBatch();
    }

    async function startMorningMeeting() {
      if (!(await ensureSignedIn())) return;
      selectedPitchIds.clear();
      const res = await authFetch('/api/meetings/start', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ step_delay: 0.75 }) });
      if (!res.ok) { const e = await res.json(); alert(e.detail || 'Meeting busy'); return; }
      const poll = setInterval(async () => {
        const st = await (await fetch('/api/office/state')).json();
        if (st.mode !== 'meeting') { clearInterval(poll); await loadBatches(); switchTab('pitches'); }
      }, 1200);
    }

    async function approveSelectedPitches() {
      if (!(await ensureSignedIn())) return;
      const batchId = document.getElementById('batchSelect').value;
      const ids = Array.from(selectedPitchIds);
      if (!batchId || !ids.length) { alert('Select at least one case first.'); return; }
      const res = await authFetch(`/api/pitches/${batchId}/select`, {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ pitch_ids: ids, dry_run: true, privacy_status: 'private' })
      });
      if (!res.ok) { const e = await res.json(); alert(e.detail || 'Could not start production'); return; }
      selectedPitchIds.clear();
      setTimeout(() => { loadBatches(); loadJobs(); }, 1000);
      const poll = setInterval(async () => {
        const st = await (await fetch('/api/office/state')).json();
        if (st.mode !== 'producing') { clearInterval(poll); await loadBatches(); await loadJobs(); switchTab('queue'); }
      }, 1800);
    }

    function renderJobsTable(jobs) {
      const body = document.getElementById('jobsBody');
      const mList = document.getElementById('mobileJobsList');
      if (!jobs || !jobs.length) {
        body.innerHTML = '<tr><td colspan="6" class="muted">No Shorts yet.</td></tr>';
        if (mList) mList.innerHTML = '<div class="muted">No Shorts yet. Approve a morning pitch to begin!</div>';
        return;
      }
      body.innerHTML = jobs.map(j => `
        <tr class="job-row" onclick="selectJob('${j.job_id}')">
          <td><code>${j.job_id}</code></td>
          <td>${escapeHtml(j.primary_title || j.topic_title || 'Untitled')}</td>
          <td>${j.qa_score != null ? j.qa_score + '/100' : '—'}</td>
          <td><span class="pill ${j.status === 'approved' || j.status === 'published' ? 'ok' : ''}">${j.status}</span></td>
          <td>${j.publish_status || '—'}</td>
          <td class="muted">${(j.created_at || '').slice(0,19).replace('T',' ')}</td>
        </tr>
      `).join('');
      if (mList) {
        mList.innerHTML = jobs.map(j => `
          <div class="m-job-card" onclick="selectJob('${j.job_id}')">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <span class="pill ${j.status === 'approved' || j.status === 'published' ? 'ok' : 'cyan'}">${j.status}</span>
              <span class="pill gold">${j.qa_score != null ? 'QA ' + j.qa_score + '/100' : '—'}</span>
            </div>
            <div style="font-weight:700;font-size:13.5px;line-height:1.3;">${escapeHtml(j.primary_title || j.topic_title || 'Untitled')}</div>
            <div class="sub">${escapeHtml(j.publish_status || '—')} • ${(j.created_at || '').slice(0,16).replace('T',' ')}</div>
          </div>
        `).join('');
      }
    }
    window.__renderJobsTable = renderJobsTable;

    async function loadJobs() {
      if (window.__authRequired && !window.__fbUser) return;
      const res = await authFetch('/api/overview');
      if (!res.ok) return;
      const data = await res.json();
      renderJobsTable(data.jobs || []);
    }
    window.__loadJobs = loadJobs;

    async function getMediaTokenSuffix() {
      if (!window.__fbGetToken) return '';
      try {
        const tok = await window.__fbGetToken();
        return tok ? `?token=${encodeURIComponent(tok)}` : '';
      } catch (e) {
        return '';
      }
    }

    function previewFrame(url, el) {
      const vid = document.getElementById('detailVideo');
      const thumb = document.getElementById('detailThumb');
      vid.style.display = 'none';
      vid.pause();
      thumb.style.display = 'block';
      thumb.src = url;
      document.getElementById('previewModePill').textContent = 'Frame Preview';
      document.querySelectorAll('.storyboard-thumb').forEach(i => i.classList.remove('active'));
      if (el) el.classList.add('active');
    }

    async function selectJob(jobId, preserveDriveBox = false) {
      if (!(await ensureSignedIn())) return;
      currentJobId = jobId;
      const res = await authFetch(`/api/jobs/${jobId}`);
      if (!res.ok) return;
      const job = await res.json();
      const qs = await getMediaTokenSuffix();
      const assets = job.assets || {};
      const folderUrl = job.gdrive_folder_url || 'https://drive.google.com/drive/folders/1fW6vNvT1ENm8lplc4fPU_yrQzYKKkO-E';

      document.getElementById('jobDetail').style.display = 'block';
      document.getElementById('detailTitle').textContent = job.seo ? job.seo.primary_title : jobId;
      document.getElementById('detailMeta').textContent = `${job.job_id} • ${job.status} • Slot: ${job.seo ? job.seo.best_posting_window_local : '—'}`;
      document.getElementById('driveHeaderLink').href = folderUrl;

      const box = document.getElementById('driveResultBox');
      if (!preserveDriveBox) {
        if (job.publish && job.publish.video_url && job.publish.status === 'exported_to_drive') {
          box.style.display = 'block';
          box.innerHTML = `✅ <strong>Exported to Google Drive:</strong> <a href="${escapeHtml(job.publish.video_url)}" target="_blank" rel="noopener" style="color:#34d399;">Open in Drive ↗</a>`;
        } else if (job.status === 'approved') {
          box.style.display = 'block';
          box.innerHTML = `✅ Approved for export. <a href="${escapeHtml(folderUrl)}" target="_blank" rel="noopener" style="color:#34d399;">Open ZoomedSecrets Exports ↗</a>`;
        } else {
          box.style.display = 'none';
          box.innerHTML = '';
        }
      }

      const vid = document.getElementById('detailVideo');
      const thumb = document.getElementById('detailThumb');
      const emptyMsg = document.getElementById('previewEmptyMsg');
      const audio = document.getElementById('detailAudio');
      const strip = document.getElementById('storyboardStrip');
      const pill = document.getElementById('previewModePill');
      const durTxt = document.getElementById('previewDurationTxt');
      durTxt.textContent = (job.render && job.render.duration_seconds) ? `${job.render.duration_seconds}s` : '';

      if (assets.has_video) {
        const videoFile = assets.video_file || 'output.mp4';
        vid.style.display = 'block';
        thumb.style.display = 'none';
        emptyMsg.style.display = 'none';
        vid.src = `/api/media/${jobId}/${videoFile}${qs}`;
        pill.textContent = `Real MP4 Video (${videoFile})`;
      } else if (assets.has_preview_gif) {
        vid.style.display = 'none';
        vid.removeAttribute('src');
        thumb.style.display = 'block';
        emptyMsg.style.display = 'none';
        thumb.src = `/api/media/${jobId}/preview.gif${qs}`;
        pill.textContent = 'Animated Storyboard Preview';
      } else if (assets.has_thumbnail) {
        vid.style.display = 'none';
        vid.removeAttribute('src');
        thumb.style.display = 'block';
        emptyMsg.style.display = 'none';
        thumb.src = `/api/media/${jobId}/thumbnail.png${qs}`;
        pill.textContent = 'Cover Frame Preview';
      } else {
        vid.style.display = 'none';
        vid.removeAttribute('src');
        thumb.style.display = 'none';
        emptyMsg.style.display = 'block';
        pill.textContent = 'Metadata Review';
      }

      if (assets.audio_file) {
        audio.style.display = 'block';
        audio.src = `/api/media/${jobId}/${assets.audio_file}${qs}`;
      } else {
        audio.style.display = 'none';
        audio.removeAttribute('src');
      }

      const frames = Array.isArray(assets.frames) ? assets.frames : [];
      if (frames.length) {
        strip.style.display = 'flex';
        strip.innerHTML = (assets.has_preview_gif ? `<img class="storyboard-thumb active" src="/api/media/${jobId}/preview.gif${qs}" alt="Animated preview" title="Animated preview" onclick="previewFrame('/api/media/${jobId}/preview.gif${qs}', this)" />` : '') +
          frames.map((fn, i) => `<img class="storyboard-thumb" src="/api/media/${jobId}/${fn}${qs}" alt="Scene ${i+1}" title="Scene ${i+1}" onclick="previewFrame('/api/media/${jobId}/${fn}${qs}', this)" />`).join('');
      } else {
        strip.style.display = 'none';
        strip.innerHTML = '';
      }

      const links = [];
      if (assets.has_video || assets.has_preview_gif || assets.has_thumbnail || (assets.files && assets.files.length)) {
        links.push(`<a class="btn-link" href="/api/media/${jobId}/bundle.zip${qs}" target="_blank" rel="noopener">⬇ Download Bundle (.zip)</a>`);
      }
      if (assets.has_video) {
        const videoFile = assets.video_file || 'output.mp4';
        links.push(`<a class="btn-link" href="/api/media/${jobId}/${videoFile}${qs}" target="_blank" rel="noopener">⬇ ${escapeHtml(videoFile)}</a>`);
      }
      links.push(`<a class="btn-link" href="${escapeHtml(folderUrl)}" target="_blank" rel="noopener">☁ Open Drive Folder ↗</a>`);
      const extraFiles = (assets.files || []).filter(f => !['output.mp4','short.mp4','bundle.zip','preview.gif'].includes(f));
      extraFiles.forEach(f => links.push(`<a class="pill" style="text-decoration:none;" href="/api/media/${jobId}/${f}${qs}" target="_blank" rel="noopener">${escapeHtml(f)}</a>`));
      document.getElementById('detailLinks').innerHTML = links.join('');

      if (job.seo) document.getElementById('detailSeo').textContent = `${job.seo.description}\n\nTags: ${job.seo.tags.join(', ')}\nPinned: ${job.seo.pinned_comment}`;
      if (job.qa) document.getElementById('detailQa').textContent = `${job.qa.summary}\n` + job.qa.checks.map(c => `${c.passed ? '✓' : '✕'} ${c.name} (${c.score}/${c.max_score}) — ${c.note}`).join('\n');
      document.getElementById('detailEvents').textContent = (job.events || []).filter(e => e.status !== 'started').map(e => `[${e.agent_name}] ${e.duration_ms}ms — ${e.summary}`).join('\n');
    }

    async function exportJobToDrive() {
      if (!currentJobId || !(await ensureSignedIn())) return;
      const btn = document.getElementById('exportDriveBtn');
      const box = document.getElementById('driveResultBox');
      btn.disabled = true;
      btn.textContent = 'Exporting…';
      try {
        const res = await authFetch(`/api/jobs/${currentJobId}/export-drive`, { method: 'POST' });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          box.style.display = 'block';
          box.innerHTML = `⚠️ ${escapeHtml(data.detail || 'Could not export to Drive.')}`;
          return;
        }
        const qs = await getMediaTokenSuffix();
        const openUrl = data.primary_url || data.folder_url || 'https://drive.google.com/drive/folders/1fW6vNvT1ENm8lplc4fPU_yrQzYKKkO-E';
        const dlBtn = data.bundle_url ? ` • <a href="${escapeHtml(data.bundle_url + qs)}" target="_blank" rel="noopener" style="color:#22d3ee;">Download Bundle (.zip)</a>` : '';
        box.style.display = 'block';
        box.innerHTML = `${data.mode === 'uploaded' ? '☁' : '✅'} <strong>${escapeHtml(data.message || 'Ready for Google Drive!')}</strong><br><a href="${escapeHtml(openUrl)}" target="_blank" rel="noopener" style="color:#34d399;font-weight:700;">Open in Google Drive ↗</a>${dlBtn}`;
        await selectJob(currentJobId, true);
        loadJobs();
      } finally {
        btn.disabled = false;
        btn.textContent = '✓ Approve & Export to Drive';
      }
    }

    async function setJobStatus(status) {
      if (!currentJobId || !(await ensureSignedIn())) return;
      await authFetch(`/api/jobs/${currentJobId}/status/${status}`, { method: 'POST' });
      selectJob(currentJobId);
      loadJobs();
    }

    async function runDirectShort() {
      if (!(await ensureSignedIn())) return;
      const topic = document.getElementById('directTopic').value.trim() || null;
      const dry_run = document.getElementById('directDryRun').value === 'true';
      const privacy_status = document.getElementById('directPrivacy').value;
      const res = await authFetch('/api/run', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ topic, dry_run, privacy_status }) });
      document.getElementById('directMsg').textContent = res.ok ? 'All 8 workers dispatched to Office Area!' : 'Crew busy.';
    }

    async function loadConfig() {
      const c = await (await fetch('/api/config')).json();
      tzName = c.timezone || 'Asia/Colombo';
      pitchTimeStr = c.morning_pitch_time || '07:30';
      document.getElementById('lblTz').textContent = tzName;
      document.getElementById('lblPitchTime').textContent = pitchTimeStr;
      document.getElementById('cfgName').value = c.channel_name;
      document.getElementById('cfgHandle').value = c.channel_handle;
      document.getElementById('cfgNiche').value = c.niche;
      document.getElementById('cfgCta').value = c.cta_style;
      document.getElementById('cfgTz').value = tzName;
      document.getElementById('cfgPitchTime').value = pitchTimeStr;
      document.getElementById('cfgPitchCount').value = c.pitches_per_morning || 4;
      document.getElementById('cfgAutoMeeting').value = String(c.auto_morning_meeting !== false);
      const fid = c.gdrive_folder_id || '1fW6vNvT1ENm8lplc4fPU_yrQzYKKkO-E';
      const furl = c.gdrive_folder_url || `https://drive.google.com/drive/folders/${fid}`;
      document.getElementById('cfgDriveFolderId').value = fid;
      document.getElementById('cfgDriveOpenLink').href = furl;
      document.getElementById('driveHeaderLink').href = furl;
      document.getElementById('cfgDriveStatusPill').textContent = c.gdrive_configured ? '☁ Auto-Upload Ready' : '☁ Folder Linked';
      updateClock();
    }

    async function saveConfig() {
      if (!(await ensureSignedIn())) return;
      const payload = {
        channel_name: document.getElementById('cfgName').value,
        channel_handle: document.getElementById('cfgHandle').value,
        niche: document.getElementById('cfgNiche').value,
        cta_style: document.getElementById('cfgCta').value,
        timezone: document.getElementById('cfgTz').value,
        morning_pitch_time: document.getElementById('cfgPitchTime').value,
        pitches_per_morning: parseInt(document.getElementById('cfgPitchCount').value || '4', 10),
        auto_morning_meeting: document.getElementById('cfgAutoMeeting').value === 'true',
        gdrive_folder_id: document.getElementById('cfgDriveFolderId').value.trim(),
      };
      const res = await authFetch('/api/config', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload) });
      if (res.ok) {
        const data = await res.json();
        if (window.__saveConfigToCloud && data.config) {
          await window.__saveConfigToCloud(data.config);
        }
      }
      document.getElementById('cfgStatus').textContent = res.ok ? 'Saved!' : 'Error saving';
      await loadConfig();
    }

    function escapeHtml(s) {
      return String(s).replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
    }

    (async () => {
      await loadConfig();
      applyOfficeState(await (await fetch('/api/office/state')).json());
      connectSSE();
      setInterval(updateClock, 1000);
      setInterval(() => { if (!window.__authRequired || window.__fbUser) loadJobs(); }, 10000);
    })();
  </script>

  <script type="module">
    const standaloneUrl = new URL(window.location.href);
    if (standaloneUrl.hostname === '127.0.0.1') {
      standaloneUrl.hostname = 'localhost';
      window.location.replace(standaloneUrl.toString());
    }

    const fbMeta = await (await fetch('/api/firebase-config')).json();
    const fbConfig = fbMeta.config || {};
    window.__authRequired = Boolean(fbMeta.authRequired);

    if (!window.__authRequired || !fbConfig.apiKey) {
      window.__loadBatches?.();
      window.__loadJobs?.();
    } else {
      const [{ initializeApp }, { getAuth, GoogleAuthProvider, signInWithPopup, signOut, onAuthStateChanged }, { getFirestore, collection, doc, query, where, onSnapshot, setDoc }] = await Promise.all([
        import('https://www.gstatic.com/firebasejs/11.6.1/firebase-app.js'),
        import('https://www.gstatic.com/firebasejs/11.6.1/firebase-auth.js'),
        import('https://www.gstatic.com/firebasejs/11.6.1/firebase-firestore.js'),
      ]);

      const app = initializeApp(fbConfig);
      const auth = getAuth(app);
      const db = getFirestore(app, fbConfig.firestoreDatabaseId);
      const provider = new GoogleAuthProvider();

      const authBtn = document.getElementById('authBtn');
      const authBanner = document.getElementById('authBanner');
      const authBannerText = document.getElementById('authBannerText');
      const openLink = document.getElementById('openStandaloneLink');
      authBtn.style.display = 'inline-flex';
      openLink.href = standaloneUrl.toString();

      function handleFirestoreError(error, operationType, path) {
        const u = auth.currentUser;
        const errInfo = {
          error: error instanceof Error ? error.message : String(error),
          operationType,
          path,
          authInfo: {
            userId: u?.uid ?? null,
            email: u?.email ?? null,
            emailVerified: u?.emailVerified ?? null,
            isAnonymous: u?.isAnonymous ?? null,
            tenantId: u?.tenantId ?? null,
            providerInfo: u?.providerData?.map((p) => ({ providerId: p.providerId, email: p.email })) || [],
          },
        };
        console.error('Firestore Error: ', JSON.stringify(errInfo));
      }

      window.__fbGetToken = async () => auth.currentUser ? await auth.currentUser.getIdToken() : '';

      window.__fbSignIn = async () => {
        try {
          if (window.self !== window.top) {
            authBanner.style.display = 'flex';
            openLink.style.display = 'inline';
          }
          await signInWithPopup(auth, provider);
          return true;
        } catch (err) {
          authBanner.style.display = 'flex';
          authBannerText.textContent = 'Sign-in could not complete in this popup. Open the app directly in your browser to sign in.';
          openLink.style.display = 'inline';
          return false;
        }
      };

      window.__fbSignOut = async () => {
        await signOut(auth);
      };

      window.__saveConfigToCloud = async (cfgPayload) => {
        if (!auth.currentUser) return;
        try {
          await setDoc(doc(db, 'channel_configs', auth.currentUser.uid), {
            ownerId: auth.currentUser.uid,
            channel_name: cfgPayload.channel_name,
            channel_handle: cfgPayload.channel_handle,
            niche: cfgPayload.niche,
            cta_style: cfgPayload.cta_style,
            timezone: cfgPayload.timezone,
            morning_pitch_time: cfgPayload.morning_pitch_time,
            pitches_per_morning: Number(cfgPayload.pitches_per_morning || 4),
            auto_morning_meeting: Boolean(cfgPayload.auto_morning_meeting),
            gdrive_folder_id: String(cfgPayload.gdrive_folder_id || '').slice(0, 128),
            updatedAt: new Date().toISOString(),
          });
        } catch (err) {
          handleFirestoreError(err, 'write', `channel_configs/${auth.currentUser.uid}`);
        }
      };

      let unsubBatches = null;
      let unsubJobs = null;

      onAuthStateChanged(auth, async (user) => {
        unsubBatches?.(); unsubBatches = null;
        unsubJobs?.(); unsubJobs = null;
        window.__fbUser = user || null;

        if (!user) {
          authBtn.textContent = 'Sign in with Google';
          authBanner.style.display = 'flex';
          window.__connectSSE?.('');
          window.__renderMeetingFeed?.([]);
          window.__renderManualTasks?.([]);
          window.__loadBatches?.();
          return;
        }

        authBtn.textContent = `Sign out (${(user.email || '').split('@')[0]})`;
        authBanner.style.display = 'none';

        try {
          const token = await user.getIdToken();
          window.__connectSSE?.(token);
        } catch (e) {}

        window.__loadMeetingFeed?.();

        const qBatches = query(collection(db, 'pitch_batches'), where('ownerId', '==', user.uid));
        unsubBatches = onSnapshot(
          qBatches,
          (snap) => {
            const list = snap.docs.map(d => d.data()).sort((a, b) => (b.created_at || '').localeCompare(a.created_at || ''));
            window.__renderBatchesList?.(list);
          },
          (err) => handleFirestoreError(err, 'list', 'pitch_batches')
        );

        const qJobs = query(collection(db, 'shorts_jobs'), where('ownerId', '==', user.uid));
        unsubJobs = onSnapshot(
          qJobs,
          (snap) => {
            const list = snap.docs.map(d => d.data()).sort((a, b) => (b.created_at || '').localeCompare(a.created_at || ''));
            window.__renderJobsTable?.(list);
          },
          (err) => handleFirestoreError(err, 'list', 'shorts_jobs')
        );

        window.__loadBatches?.();
        window.__loadJobs?.();
      });
    }
  </script>

  <nav class="mobile-nav" aria-label="Mobile Navigation">
    <button class="mnav-btn active" data-mview="office" onclick="setMobileView('office')">
      <span class="ico">🏢</span><span>Office</span>
    </button>
    <button class="mnav-btn" data-mview="chat" onclick="setMobileView('chat')">
      <span class="ico">💬</span><span>Chat</span>
    </button>
    <button class="mnav-btn" data-mview="pitches" onclick="setMobileView('pitches')">
      <span class="ico">📥</span><span>Pitches</span>
      <span class="mnav-badge" id="mPitchBadge">0</span>
    </button>
    <button class="mnav-btn" data-mview="queue" onclick="setMobileView('queue')">
      <span class="ico">🎬</span><span>Queue</span>
    </button>
    <button class="mnav-btn" data-mview="more" onclick="setMobileView('more')">
      <span class="ico">⚙</span><span>Config</span>
    </button>
  </nav>
</body>
</html>
"""
