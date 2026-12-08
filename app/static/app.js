const $ = (id) => document.getElementById(id);
const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ---------------- Live recording ---------------- */
let ws, ctx, stream, node, recording = false;

async function startRec() {
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
    });
  } catch (e) {
    alert("Mic access failed: " + e.message + "\n(Use http://localhost or HTTPS)");
    return;
  }
  const proto = location.protocol === "https:" ? "wss" : "ws";
  ws = new WebSocket(`${proto}://${location.host}/ws/transcribe?lang=${$("lang").value}`);
  ws.binaryType = "arraybuffer";
  ws.onmessage = (ev) => onMsg(JSON.parse(ev.data));
  ws.onclose = () => recording && stopRec(false);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  ctx = new AudioContext();
  await ctx.audioWorklet.addModule("/audio-worklet.js");
  const src = ctx.createMediaStreamSource(stream);
  node = new AudioWorkletNode(ctx, "pcm-processor");
  node.port.onmessage = (e) => ws.readyState === 1 && ws.send(e.data);
  const mute = ctx.createGain(); mute.gain.value = 0;
  src.connect(node); node.connect(mute); mute.connect(ctx.destination);

  recording = true;
  $("recBtn").textContent = "■ Stop";
  $("recBtn").className = "rec";
  $("lang").disabled = true;
  setStatus("Listening…", true);
  if (!$("live").querySelector(".line")) $("live").innerHTML = "";
}

function stopRec(sendStop = true) {
  recording = false;
  if (sendStop && ws && ws.readyState === 1) ws.send(JSON.stringify({ type: "stop" }));
  stream && stream.getTracks().forEach((t) => t.stop());
  node && node.disconnect();
  ctx && ctx.close();
  $("recBtn").textContent = "● Start recording";
  $("recBtn").className = "primary";
  $("lang").disabled = false;
  setStatus("Idle");
  setTimeout(() => ws && ws.readyState === 1 && ws.close(), 8000); // allow final result to arrive
}

function setStatus(t, live = false) {
  $("status").textContent = t;
  $("status").className = live ? "live" : "";
}

function onMsg(m) {
  const live = $("live");
  let p = live.querySelector(".partial");
  if (m.type === "partial") {
    if (!p) { p = document.createElement("div"); p.className = "line partial"; live.appendChild(p); }
    p.textContent = m.text;
    if (!m.text) p.remove();
  } else if (m.type === "final") {
    p && p.remove();
    const d = document.createElement("div");
    d.className = "line";
    d.innerHTML = `${esc(m.text)} <span class="tag">${esc(m.language || "?")}</span>`;
    live.appendChild(d);
    loadRows();
  }
  live.scrollTop = live.scrollHeight;
}

$("recBtn").onclick = () => (recording ? stopRec() : startRec());
$("clearBtn").onclick = () => ($("live").innerHTML = "");

/* ---------------- History CRUD ---------------- */
const LIMIT = 10;
let offset = 0, total = 0, editingId = null, searchTimer;

async function api(path, opts = {}) {
  const r = await fetch("/api" + path, { headers: { "Content-Type": "application/json" }, ...opts });
  if (!r.ok) throw new Error((await r.text()) || r.status);
  return r.status === 204 ? null : r.json();
}

async function loadRows() {
  const q = encodeURIComponent($("search").value.trim());
  const data = await api(`/transcriptions?limit=${LIMIT}&offset=${offset}&search=${q}`);
  total = data.total;
  if (offset >= total && offset > 0) { offset = Math.max(0, offset - LIMIT); return loadRows(); }
  $("rows").innerHTML = data.items.map((t) => `
    <tr>
      <td>${t.id}</td>
      <td class="text">${esc(t.text)}</td>
      <td><span class="tag">${esc(t.language || "-")}</span> <span class="tag">${t.source}</span></td>
      <td>${t.duration_seconds ?? "-"}s</td>
      <td>${new Date(t.created_at).toLocaleString()}</td>
      <td>
        <button class="sm" data-edit="${t.id}">Edit</button>
        <button class="sm danger" data-del="${t.id}">Delete</button>
      </td>
    </tr>`).join("") || `<tr><td colspan="6" style="color:var(--mut)">No transcriptions yet.</td></tr>`;
  $("count").textContent = total ? `${offset + 1}–${Math.min(offset + LIMIT, total)} of ${total}` : "0 items";
  $("prev").disabled = offset === 0;
  $("next").disabled = offset + LIMIT >= total;
}

$("rows").onclick = async (e) => {
  const id = e.target.dataset.edit || e.target.dataset.del;
  if (!id) return;
  if (e.target.dataset.del) {
    if (confirm("Delete this transcription?")) { await api(`/transcriptions/${id}`, { method: "DELETE" }); loadRows(); }
  } else {
    const t = await api(`/transcriptions/${id}`);
    openDlg("Edit transcription", t.text, t.language || "", id);
  }
};

function openDlg(title, text, lang, id) {
  editingId = id;
  $("dlgTitle").textContent = title;
  $("dlgText").value = text;
  $("dlgLang").value = lang;
  $("dlg").showModal();
}
$("addBtn").onclick = () => openDlg("Add transcription", "", "", null);
$("dlgCancel").onclick = () => $("dlg").close();
$("dlgSave").onclick = async () => {
  const text = $("dlgText").value.trim();
  if (!text) return alert("Text is required");
  const body = JSON.stringify({ text, language: $("dlgLang").value.trim() || null });
  if (editingId) await api(`/transcriptions/${editingId}`, { method: "PUT", body });
  else await api("/transcriptions", { method: "POST", body });
  $("dlg").close();
  loadRows();
};

$("prev").onclick = () => { offset = Math.max(0, offset - LIMIT); loadRows(); };
$("next").onclick = () => { offset += LIMIT; loadRows(); };
$("search").oninput = () => { clearTimeout(searchTimer); searchTimer = setTimeout(() => { offset = 0; loadRows(); }, 300); };

loadRows();
