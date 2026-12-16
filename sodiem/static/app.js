"use strict";

const $ = (id) => document.getElementById(id);
const PEOPLE = { alice: "Alice", bob: "Bob", carol: "Carol", mallory: "Mallory", root: "Quản trị" };
const ACT = { read: "Xem", write: "Sửa", delete: "Xóa" };
let me = null;
let adminTimer = null;

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function token() {
  try { return sessionStorage.getItem("sodiem-token"); } catch { return null; }
}

// Chỉ chuyển giữa ba cổng cục bộ đã cấu hình. Token ở nguyên trong tab.
const homePort = location.port;
const cluster = ["9001", "9002", "9003"];
const ports = ["localhost", "127.0.0.1"].includes(location.hostname) && cluster.includes(homePort)
  ? [homePort, ...cluster.filter(p => p !== homePort)] : [homePort];
const nodeLabel = port => cluster.includes(port) ? "node-" + "abc"[cluster.indexOf(port)] : location.host;
const originFor = port => port === homePort ? "" : location.protocol + "//" + location.hostname + ":" + port;
let activePort = homePort;
let offline = false;
let checking = null;
let routeRevision = 0;

async function probe(port) {
  try {
    const r = await fetch(originFor(port) + "/health", {cache:"no-store", redirect:"error", signal:AbortSignal.timeout(1500)});
    const data = await r.json();
    if (ports.length > 1 && data.node_id !== nodeLabel(port)) return null;
    return r.ok && data.status === "ok" ? "up" : data.simulated ? "simulated" : null;
  } catch {
    return null;
  }
}

function showRoute(port, originReady) {
  const previous = activePort;
  const changed = port !== activePort || offline;
  if (changed) routeRevision++;
  activePort = port;
  offline = false;
  const label = nodeLabel(port);
  $("outage").hidden = true;
  $("page-book").inert = false;
  $("me-node").textContent = label + " · " + port;
  $("lg-node").textContent = label + " · cổng " + port;
  document.title = "Sổ điểm DS · " + label;
  $("routing").hidden = port === homePort;
  $("return-home").hidden = !originReady || port === homePort;
  if (port !== homePort) {
    if (changed) $("route-title").textContent = "Đã tự chuyển từ " + nodeLabel(previous) + " sang " + label;
    $("route-message").textContent = originReady
      ? nodeLabel(homePort) + " đã hoạt động trở lại. Phiên hiện tại vẫn dùng " + label + "."
      : "Đang dùng cổng " + port + " thay cho cổng " + homePort + ". Bạn có thể tiếp tục làm việc.";
  }
  if (changed && me?.user && !me.admin && !$("detail").open) {
    loadGrades();
    loadShares();
  }
}

async function checkRoute() {
  const current = activePort;
  const results = await Promise.all(ports.map(probe));
  const alive = port => results[ports.indexOf(port)] === "up";
  const next = alive(current) ? current : ports.find(alive);
  if (next) {
    showRoute(next, alive(homePort));
    return true;
  }
  // Vẫn cho phép root điều khiển khi cả ba dịch vụ điểm đều tắt mô phỏng.
  const control = ports.find((p,i) => results[i] === "simulated");
  if (control) activePort = control;
  if (!offline) routeRevision++;
  offline = true;
  $("routing").hidden = true;
  $("outage").hidden = false;
  $("outage").textContent = "Chưa có nút phục vụ bảng điểm. Đang thử lại mỗi 3 giây." +
    (control ? " Quản trị viên vẫn có thể bật nút." : "");
  $("lg-node").textContent = "Chưa có nút phục vụ điểm";
  $("me-node").textContent = control ? nodeLabel(control) + " · quản trị" : "Mất kết nối";
  $("page-book").inert = true;
  return false;
}

function healthCheck() {
  if (!checking) checking = checkRoute().finally(() => { checking = null; });
  return checking;
}

$("return-home").onclick = async () => {
  await healthCheck();
  if (await probe(homePort) === "up") showRoute(homePort, true);
};

async function api(path, method = "GET", body) {
  const headers = { "Content-Type": "application/json" };
  const session = token();
  if (session) headers.Authorization = "Bearer " + session;
  const safe = method === "GET" || path === "/app/login";
  const control = path.startsWith("/app/admin") || path === "/app/me" || (path === "/app/login" && body.user === "root");
  if (offline && !control && !await healthCheck()) throw new Error("Không còn nút phục vụ bảng điểm.");
  let r, data;
  for (let attempt = 0; attempt < 2; attempt++) {
    const port = activePort;
    const revision = routeRevision;
    try {
      r = await fetch(originFor(port) + path, {method, headers, redirect:"error", signal:AbortSignal.timeout(8000),
        body: body === undefined ? undefined : JSON.stringify(body)});
      data = await r.json();
    } catch {
      r = null;
    }
    if (r && ![502,503,504].includes(r.status) && !(safe && revision !== routeRevision)) break;
    await healthCheck();
    if (token() !== session) throw new Error("Phiên đã thay đổi.");
    // 503 mô phỏng được trả trước khi xử lý. Không phát lại yêu cầu ghi không rõ kết quả.
    if (!safe && !data?.simulated) {
      if (r) break;
      throw new Error("Mất kết nối khi gửi. Hãy tải lại để kiểm tra kết quả trước khi thử lại.");
    }
    if (attempt || port === activePort) {
      if (r) break;
      throw new Error("Không kết nối được nút phục vụ. Vui lòng thử lại.");
    }
    data = null;
  }
  if (session !== token()) throw new Error("Phiên đã thay đổi.");
  if (r.status === 401 && path !== "/app/login") { logout(); throw new Error(data.detail || "Phiên đã hết hạn"); }
  if (!r.ok) {
    const d = data.detail;
    throw new Error(Array.isArray(d) ? d.map((x) => x.msg).join("; ") : d || `Lỗi ${r.status}`);
  }
  return data;
}

function notice(text, kind = "ok") {
  const n = $("notice");
  n.textContent = text;
  n.className = "notice " + kind;
  n.hidden = false;
}

const time = (s) => new Date(s * 1000).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });

/* ---------- đăng nhập ---------- */

async function onLogin(ev) {
  ev.preventDefault();
  $("lg-error").hidden = true;
  try {
    const out = await api("/app/login", "POST", { user: $("lg-user").value.trim(), password: $("lg-pass").value });
    try { sessionStorage.setItem("sodiem-token", out.token); } catch { /* tab riêng tư: phiên chỉ sống trong biến */ }
    $("lg-pass").value = "";
    start(out.profile);
  } catch (e) {
    $("lg-error").textContent = e.message;
    $("lg-error").hidden = false;
  }
}

function logout() {
  resetTrial();
  openLab("overview");
  for (const id of ["recent", "disks", "alerts-heading", "given", "received"]) $(id).replaceChildren();
  try { sessionStorage.removeItem("sodiem-token"); } catch { /* bỏ qua */ }
  me = null;
  clearBook();
  latest = null;
  $("switches").replaceChildren();
  $("sim-result").textContent = "Tắt một nút để thử ghi điểm ở nút khác. Bật lại để nhận các thay đổi.";
  paused = false;
  $("network").querySelectorAll("button").forEach(b => b.remove());
  for (const id of ["metrics", "nodes", "audit-list", "incidents", "updated", "admin-meta"]) $(id).replaceChildren();
  $("tk-text").value = "";
  clearInterval(adminTimer);
  $("notice").hidden = true;
  $("app-view").hidden = true;
  $("login-view").hidden = false;
  $("lg-user").focus();
}

/* ---------- bảng điểm ---------- */

let grades = [];
let records = {};
let mean = 0;
let editing = "";
const display = x => x == null ? "—" : x.toLocaleString("vi-VN", {minimumFractionDigits: 1, maximumFractionDigits: 1});
const band = x => x < 5 ? 0 : x < 7 ? 1 : x < 8.5 ? 2 : 3;
const title = name => PEOPLE[name] || name[0].toUpperCase() + name.slice(1);
const filtered = () => grades.filter(([name, score]) => {
  const query = $("student-search").value.trim().toLowerCase();
  return (name + " " + records[name].code).toLowerCase().includes(query) &&
    (!$("range").value || band(score) === Number($("range").value));
});
function clearBook() {
  grades = [];
  records = {};
  $("detail").close();
  $("changes").replaceChildren();
  $("parts").replaceChildren();
  $("distribution").hidden = $("shown").hidden = true;
  $("student-search").value = $("range").value = "";
  $("grades").replaceChildren();
  $("summary").replaceChildren();
  $("insights").hidden = true;
  $("book-meta").textContent = "";
}

function showBook(data, details) {
  records = details;
  grades = Object.entries(data);
  const points = Object.values(data);
  $("insights").hidden = !points.length;
  if (!points.length) return;
  mean = points.reduce((sum, x) => sum + x, 0) / points.length;
  $("summary").replaceChildren(metric("Sinh viên", points.length), metric("Trung bình", mean.toFixed(2).replace(".", ",")), metric("Thấp nhất", display(Math.min(...points))), metric("Cao nhất", display(Math.max(...points))));
  $("grades").replaceChildren();
  $("distribution").hidden = $("shown").hidden = false;
  $("bands").replaceChildren(...["Dưới 5", "5 – dưới 7", "7 – dưới 8,5", "8,5 – 10"].map((label, i) => {
    const count = points.filter(x => band(x) === i).length;
    const button = el("button", "band");
    const bar = el("progress");
    bar.max = points.length;
    bar.value = count;
    button.append(el("span", "", label), bar, el("b", "", count + " SV"));
    button.onclick = () => {
      $("range").value = $("range").value === String(i) ? "" : String(i);
      sortBook();
    };
    return button;
  }));
  sortBook();
}

function sortBook() {
  const by = $("order").value;
  grades.sort(([a, x], [b, y]) => (by === "high" ? y - x : by === "low" ? x - y : 0) || a.localeCompare(b));
  const list = filtered();
  $("grades").replaceChildren(...list.map(([name, score]) => row(name, score)));
  $("shown").textContent = list.length ? `Hiển thị ${list.length}/${grades.length} sinh viên · Trọng số minh họa · Thang điểm 10` : "Không tìm thấy sinh viên phù hợp.";
  $("csv").disabled = !list.length;
  [...$("bands").children].forEach((btn,i) => btn.setAttribute("aria-pressed", $("range").value === String(i)));
}
$("order").onchange = $("range").onchange = $("student-search").oninput = sortBook;
$("csv").onclick = () => {
  const list = filtered();
  if (!list.length) return;
  const csv = ["Mã SV,Sinh viên,Chuyên cần 10%,Giữa kỳ 30%,Cuối kỳ 60%,Tổng kết", ...list.map(([name, score]) =>
    [records[name].code, title(name), ...(records[name].parts || ["","",""]), score].join(","))].join("\r\n");
  const link = el("a");
  link.href = URL.createObjectURL(new Blob(["\uFEFF", csv], {type: "text/csv;charset=utf-8"}));
  link.download = "bang-diem-ds.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};

async function loadGrades() {
  const body = $("grades");
  const session = token();
  try {
    const out = await api("/app/grades");
    if (session !== token()) return;
    $("book-meta").textContent = `Phiên bản ${out.version} · xử lý bởi ${out.node}` + (out.via === "capability" ? " · bằng quyền được chia sẻ" : "");
    showBook(out.grades, out.details);
  } catch (e) {
    if (session !== token()) return;
    clearBook();
    const tr = el("tr");
    const td = el("td", "empty", e.message);
    td.colSpan = 6;
    tr.append(td);
    body.replaceChildren(tr);
  }
}

function row(student, score) {
  const tr = el("tr");
  tr.dataset.student = student;
  const record = records[student];
  const name = el("td", "student", title(student));
  name.append(el("small", "", record.code));
  tr.append(name);
  for (const x of record.parts || [null,null,null]) tr.append(el("td", "", display(x)));
  const total = el("td", "final-score", display(score));
  const bar = el("progress");
  bar.max = 10;
  bar.value = score;
  total.append(bar);
  const act = el("td", "right");
  const open = el("button", "ghost", "Chi tiết");
  open.setAttribute("aria-label", "Chi tiết " + title(student));
  open.onclick = () => openDetail(student, score);
  act.append(open);
  tr.append(total, act);
  return tr;
}

function preview() {
  const manual = $("manual").checked;
  $("direct").hidden = $("direct").disabled = $("manual-note").hidden = manual === false;
  $("parts").hidden = manual;
  const inputs = [...$("parts").querySelectorAll("input")];
  inputs.forEach(input => input.disabled = manual || !me.can_write);
  const values = inputs.map(input => input.valueAsNumber);
  const weighted = values.reduce((sum,x,i) => sum + Math.round(x * 10) * [1,3,6][i], 0);
  const score = manual ? $("direct").valueAsNumber : Math.round(weighted / 10) / 10;
  const valid = Number.isFinite(score) && (manual ? $("direct").validity.valid : inputs.every(x => x.validity.valid));
  $("total").textContent = valid ? display(score) + " / 10" : "—";
  const diff = score - mean;
  $("comparison").textContent = !valid ? "" : Math.abs(diff) < 0.005 ? "Bằng trung bình lớp" :
    (diff > 0 ? "Cao hơn" : "Thấp hơn") + " trung bình lớp " + Math.abs(diff).toFixed(2).replace(".", ",") + " điểm";
  $("formula").textContent = manual ? "Điểm tổng nhập trực tiếp." : "Chuyên cần × 10% + Giữa kỳ × 30% + Cuối kỳ × 60%";
}

function openDetail(student, score) {
  editing = student;
  const r = records[student];
  $("detail-title").textContent = title(student) + " · " + r.code;
  $("detail-meta").textContent = "Các hệ thống phân tán · " + (r.version ? "Phiên bản " + r.version : "Dữ liệu mẫu");
  $("parts").replaceChildren(...["Chuyên cần", "Giữa kỳ", "Cuối kỳ"].map((label, i) => {
    const field = el("label", "", label + " · " + [10,30,60][i] + "%");
    const input = el("input");
    Object.assign(input, {type:"number", min:0, max:10, step:0.1, required:true, value:r.parts?.[i] ?? ""});
    field.append(input);
    return field;
  }));
  $("manual").checked = !r.parts;
  $("direct").value = score;
  $("save-tools").hidden = !me.can_write;
  $("grade-error").textContent = "";
  $("changes").replaceChildren(...r.history.map(change => {
    const entry = el("div", "change");
    entry.append(el("b", "", display(change.before) + " → " + display(change.after)),
      el("span", "", change.by + " · " + change.node),
      el("small", "", new Date(change.at * 1000).toLocaleString("vi-VN")));
    if (change.parts) entry.append(el("small", "", "Thành phần: " + change.parts.map(display).join(" / ")));
    return entry;
  }));
  if (!r.history.length) $("changes").append(el("p","meta","Chưa ghi nhận lần sửa nào."));
  preview();
  $("detail").showModal();
}
$("close-detail").onclick = () => $("detail").close();
$("edit-grade").oninput = preview;
$("edit-grade").onsubmit = async event => {
  event.preventDefault();
  if (!me?.can_write) return;
  const session = token();
  const student = editing;
  const body = $("manual").checked ? {score: $("direct").valueAsNumber} :
    {parts: [...$("parts").querySelectorAll("input")].map(input => input.valueAsNumber)};
  $("save-score").disabled = true;
  try {
    const out = await api("/app/grades/" + encodeURIComponent(student), "PUT", body);
    if (session !== token()) return;
    if (editing === student) $("detail").close();
    const reps = Object.entries(out.replicas).map(([n, status]) => n + " " + status).join(", ");
    notice("Đã lưu điểm " + title(student) + " tại " + out.node + " · " + reps);
    await loadGrades();
  } catch (e) {
    $("grade-error").textContent = e.message;
  } finally {
    $("save-score").disabled = false;
  }
};

/* ---------- chia sẻ ---------- */

async function loadShares() {
  try {
    const out = await api("/app/shares");
    const fill = (ul, list, who) => {
      ul.replaceChildren();
      if (!list.length) ul.append(el("li", "empty", "Chưa có"));
      for (const s of list) {
        const li = el("li");
        li.append(el("b", "", `${who(s)} · ${s.actions.map((a) => ACT[a]).join(", ")}`),
          el("span", "", `đến ${time(s.expires)}` + (s.may_delegate ? " · được chia sẻ tiếp" : "") + (s.depth ? ` · cấp ${s.depth + 1}` : "") + ` · ký bởi ${s.node}`));
        if (!s.ticket) {
          const revoke = el("button", "ghost danger revoke", "Thu hồi");
          revoke.onclick = async () => {
            if (!confirm("Thu hồi vé của " + title(s.subject) + " và mọi vé cấp tiếp từ vé này?")) return;
            revoke.disabled = true;
            try {
              const result = await api("/app/shares/" + s.id + "/revoke", "POST", {});
              notice(result.pending.length ? "Đã thu hồi. Chờ đồng bộ với " + result.pending.join(", ") :
                "Đã thu hồi vé và quyền cấp tiếp. Người nhận bấm Tải lại để kiểm tra.", result.pending.length ? "warn" : "");
              await loadShares();
            } catch (e) { notice(e.message, "warn"); revoke.disabled = false; }
          };
          li.append(revoke);
        }
        if (s.ticket) {
          const copy = el("button", "ghost", "Sao chép vé");
          copy.addEventListener("click", async () => {
            const text = JSON.stringify(s.ticket, null, 2);
            try { await navigator.clipboard.writeText(text); notice("Đã sao chép vé vào clipboard."); }
            catch { $("tk-text").value = text; notice("Không truy cập được clipboard; vé đã đặt vào ô Dùng vé.", "warn"); }
          });
          li.append(copy);
        }
        ul.append(li);
      }
    };
    fill($("received"), out.received, (s) => `Từ ${PEOPLE[s.issuer] || s.issuer}`);
    fill($("given"), out.given, (s) => `Cho ${PEOPLE[s.subject] || s.subject}`);
  } catch (e) {
    notice(e.message, "err");
  }
}

async function onShare(ev) {
  ev.preventDefault();
  const actions = [...$("share-form").querySelectorAll("fieldset input:checked")].map((x) => x.value);
  if (!actions.length) return notice("Chọn ít nhất một quyền.", "err");
  const to = $("sh-to").value;
  try {
    const out = await api("/app/shares", "POST", { to, actions, minutes: Number($("sh-min").value), may_delegate: $("sh-deleg").checked });
    notice(`Đã chia sẻ quyền ${actions.map((a) => ACT[a]).join(", ")} cho ${PEOPLE[to]}. Ký bởi ${out.node}.`);
    loadShares();
  } catch (e) {
    notice(e.message, "err");
  }
}

async function useTicket() {
  const session = token();
  let ticket;
  try { ticket = JSON.parse($("tk-text").value); } catch { return notice("Vé không phải JSON hợp lệ.", "err"); }
  try {
    const out = await api("/app/grades/ticket", "POST", { ticket });
    if (session !== token()) return;
    $("book-meta").textContent = `Phiên bản ${out.version} · xử lý bởi ${out.node} · bằng vé vừa dán`;
    showBook(out.grades, out.details);
    notice(`Vé hợp lệ, ${out.node} cho xem bảng điểm.`);
  } catch (e) {
    notice(e.message, "err");
  }
}

/* ---------- quản trị ---------- */

let latest = null;
let paused = false;
let selected = "";
let loading = false;
let switching = false;

function renderSwitches(nodes) {
  for (const n of nodes) {
    let btn = [...$("switches").children].find(b => b.dataset.node === n.node_id);
    if (!btn) {
      btn = el("button", "power");
      btn.dataset.node = n.node_id;
      btn.onclick = () => simulate(btn.dataset.node);
      $("switches").append(btn);
    }
    btn.classList.toggle("restore", !!n.simulated);
    btn.disabled = switching || paused || (!n.reachable && !n.simulated);
    btn.textContent = n.simulated ? "Bật " + n.node_id : n.reachable ? "Tắt " + n.node_id : n.node_id + " mất kết nối";
    btn.title = n.simulated ? "Bật và đồng bộ ngay" : n.reachable ? "Mô phỏng ngừng phục vụ điểm" : "Tiến trình thực tế không phản hồi";
  }
}

async function simulate(id) {
  if (switching || paused || !latest) return;
  const n = latest.nodes.find(item => item.node_id === id);
  if (!n || (!n.reachable && !n.simulated)) return;
  const session = token();
  switching = true;
  selected = id;
  $("pause").disabled = true;
  renderSwitches(latest.nodes);
  $("sim-result").textContent = n.reachable ? "Đang ngắt " + id + "…" : "Đang bật và đồng bộ " + id + "…";
  try {
    const result = await api("/app/admin/simulation", "POST", {node:id, offline:n.reachable});
    if (session !== token()) return;
    $("sim-result").textContent = result.offline
      ? `Đã tắt ${id} ở phiên bản ${result.version}. Nút này ngừng đọc, ghi và đồng bộ điểm.`
      : `Đã bật ${id}. Phiên bản trước khi bật: ${result.before}. Hiện tại: ${result.version}. Phản hồi từ ${result.peers} nút.`;
  } catch (e) {
    if (session === token()) $("sim-result").textContent = e.message;
  } finally {
    switching = false;
    $("pause").disabled = false;
    if (latest) renderSwitches(latest.nodes);
    await loadAdmin();
  }
}

function metric(label, value) {
  const box = el("div", "metric");
  box.append(el("span", "", label), el("b", "", String(value)));
  return box;
}

function renderDetail() {
  if (!latest) return;
  const n = latest.nodes.find(n => n.node_id === selected);
  for (const b of $("network").querySelectorAll("button")) b.setAttribute("aria-pressed", b.dataset.node === selected);
  drawArchive(n);
  const card = nodeCard(n);
  const list = $("audit-list");
  const items = [...card.querySelectorAll(".tail li")].filter(li => li.dataset.event.startsWith($("events").value));
  list.replaceChildren(...items);
  if (!items.length) list.append(el("li", "empty", n.reachable ? "Không có sự kiện phù hợp trong 8 bản ghi gần nhất." : "Không lấy được nhật ký."));
  card.querySelector(".tail")?.remove();
  $("log-title").textContent = "Nhật ký · " + selected;
  $("nodes").replaceChildren(card);
}

$("events").onchange = renderDetail;
$("pause").onclick = () => {
  paused = !paused;
  $("pause").textContent = paused ? "Tiếp tục cập nhật" : "Tạm dừng cập nhật";
  if (paused) $("updated").textContent = $("updated").textContent.split(" · ")[0];
  $("live").textContent = paused ? "Đã dừng" : "Đang tải";
  if (latest) renderSwitches(latest.nodes);
  if (paused) renderDetail();
  else loadAdmin();
};

function overview(out, ms, incidents) {
  const previous = latest;
  latest = out;
  out.nodes.sort((a,b) => a.node_id.localeCompare(b.node_id));
  if (!out.nodes.some(n => n.node_id === selected)) selected = out.node;
  renderSwitches(out.nodes);
  const online = out.nodes.filter(n => n.reachable);
  $("updated").textContent = "Cập nhật lúc " + new Date().toLocaleTimeString("vi-VN") + " · mỗi 3 giây";
  $("live").textContent = "Trực tiếp";
  $("metrics").replaceChildren(metric("Nút hoạt động", online.length + "/" + out.nodes.length),
    metric("Nhật ký hợp lệ", online.filter(n => n.audit.valid).length + "/" + online.length),
    metric("Sự cố xác nhận", incidents), metric("Phản hồi quản trị", ms + " ms"));
  const map = $("network");
  out.nodes.forEach((n, i) => {
    let btn = map.querySelectorAll("button")[i];
    if (!btn) {
      btn = el("button", "endpoint");
      btn.dataset.node = n.node_id;
      btn.onclick = () => { selected = btn.dataset.node; renderDetail(); };
      map.append(btn);
    }
    const before = previous?.nodes.find(old => old.node_id === n.node_id);
    if (n.last_sync && before && n.last_sync !== before.last_sync) {
      btn.classList.add("synced");
      setTimeout(() => btn.classList.remove("synced"), 1100);
    }
    btn.classList.toggle("offline", !n.reachable);
    btn.replaceChildren(el("b", "", n.node_id), el("small", "", n.reachable ? "Phiên bản " + n.grades_version : n.simulated ? "Tắt mô phỏng" : "Mất kết nối"));
  });
  [[0,1],[0,2],[1,2]].forEach(([a,b], i) => {
    const pair = [out.nodes[a], out.nodes[b]];
    map.querySelectorAll("path")[i].classList.toggle("lost", !pair.every(n => n?.reachable));
  });
  renderDetail();
}

async function loadAdmin() {
  if (paused || switching || loading || !me?.admin) return;
  loading = true;
  const session = token();
  const startTime = performance.now();
  try {
    const out = await api("/app/admin");
    if (paused || switching || session !== token()) return;
    const ms = Math.round(performance.now() - startTime);
    const up = out.nodes.filter((n) => n.reachable).length;
    $("admin-meta").textContent = `${up}/${out.nodes.length} node hoạt động · số liệu lấy qua ${out.node}`;

    const seen = new Map();
    out.nodes.filter((n) => n.reachable).forEach((n) => n.incidents.forEach((i) => {
      const k = i.kind + i.source;
      if (!seen.has(k) || seen.get(k).reporters.length < i.reporters.length) seen.set(k, i);
    }));
    overview(out, ms, seen.size);
    const ul = $("incidents");
    ul.replaceChildren();
    if (!seen.size) ul.append(el("li", "empty", "Chưa có sự cố"));
    for (const i of seen.values()) {
      const li = el("li");
      li.append(el("b", "", `${i.kind} · ${i.source}`), el("span", "", `${i.evidence} · báo bởi ${i.reporters.join(", ")}`));
      ul.append(li);
    }
  } catch (e) {
    if (session === token()) {
      $("live").textContent = "Dữ liệu cũ";
      $("updated").textContent = "Không thể cập nhật · " + e.message;
    }
  } finally {
    loading = false;
  }
}

function nodeCard(n) {
  const card = el("article", "panel node" + (n.reachable ? "" : " down"));
  const head = el("div", "panel-head");
  head.append(el("h3", "", n.node_id), el("span", n.reachable ? "state ok" : "state off", n.reachable ? "hoạt động" : n.simulated ? "tắt mô phỏng" : "không phản hồi"));
  card.append(head);
  if (!n.reachable) {
    if (n.simulated) {
      card.append(el("p", "meta", "Dịch vụ điểm tạm ngừng. Dữ liệu SQLite vẫn được giữ nguyên. Kênh quản trị vẫn mở."));
      const restore = el("button", "primary", "Bật lại " + n.node_id);
      restore.disabled = paused || switching;
      restore.onclick = () => simulate(n.node_id);
      card.append(restore);
      return card;
    }
    card.append(el("p", "meta", "Các node còn lại vẫn phục vụ ở cổng của chúng; người dùng chuyển sang cổng khác."));
    return card;
  }
  const a = n.audit;
  const dl = el("dl");
  const add = (k, v, cls) => { dl.append(el("dt", "", k), el("dd", cls || "", v)); };
  add("Khóa ký", n.fingerprint);
  add("Tin khóa của", n.keyring.join(", "));
  add("Nhật ký", a.valid ? `hợp lệ · ${a.length} bản ghi` : `đứt tại bản ghi #${a.broken_at}`, a.valid ? "" : "bad");
  add("Bảng điểm", `phiên bản ${n.grades_version}`);
  add("Điểm và nhật ký", n.storage);
  add("Đồng bộ", `${n.sync_count}/${n.peer_count} nút`, n.sync_count < n.peer_count ? "bad" : "");
  add("Lần nhận gần nhất", n.last_sync ? new Date(n.last_sync * 1000).toLocaleTimeString("vi-VN") : "Đang chờ");
  add("Quyền chia sẻ", n.tickets + " còn hiệu lực · " + n.revoked + " đã thu hồi");
  add("Cảnh báo", `${n.alerts} nhận · ${n.incidents.length} sự cố`, n.incidents.length ? "bad" : "");
  card.append(dl);
  const tail = el("ol", "tail");
  n.audit_tail.slice().reverse().forEach((r) => {
    const who = r.data && (r.data.subject || r.data.student || r.data.reporter || r.data.source || "");
    const li = el("li", r.data && r.data.tampered ? "bad" : "", `#${r.index} ${r.event} ${who}`.trim());
    li.dataset.event = r.event;
    li.append(el("span", "", r.hash.slice(0, 8)));
    tail.append(li);
  });
  card.append(tail);
  const drill = el("button", "ghost danger", "Diễn tập: sửa một bản ghi");
  drill.disabled = paused;
  drill.title = "Giả sử node bị chiếm và kẻ tấn công sửa nhật ký mà không tính lại hash";
  drill.addEventListener("click", async () => {
    try {
      const out = await api("/app/admin/tamper", "POST", { node: n.node_id });
      const v = out.verification;
      notice(`${out.node}: đã sửa bản ghi #${out.index} (${out.event}). Kiểm tra lại: ` + (v.valid ? "chuỗi vẫn hợp lệ." : `chuỗi đứt tại #${v.broken_at}.`), "warn");
      loadAdmin();
    } catch (e) { notice(e.message, "err"); }
  });
  card.append(drill);
  return card;
}

/* ---------- điều hướng ---------- */

function tab(name) {
  document.querySelectorAll("#tabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === name));
  $("page-book").hidden = name !== "book";
  $("page-admin").hidden = name !== "admin";
  clearInterval(adminTimer);
  if (name === "admin") { loadAdmin(); adminTimer = setInterval(loadAdmin, 3000); }
}

function start(profile, home = true) {
  if (home) {
    selected = profile.node;
    paused = false;
    $("pause").textContent = "Tạm dừng cập nhật";
    $("events").value = "";
  }
  me = profile;
  $("login-view").hidden = true;
  $("app-view").hidden = false;
  $("notice").hidden = true;
  $("me-name").textContent = profile.name;
  $("me-title").textContent = profile.title;
  $("tab-admin").hidden = !profile.admin;
  $("share-form").hidden = !profile.can_share;
  $("share-off").hidden = profile.can_share;
  $("ticket-panel").hidden = profile.can_read;
  $("me-node").textContent = profile.node + " · " + activePort;
  $("sh-to").replaceChildren(...Object.keys(PEOPLE).filter((u) => u !== profile.user && u !== "root").map((u) => new Option(PEOPLE[u], u)));
  if (home) tab(profile.admin ? "admin" : "book");
  loadGrades();
  loadShares();
}

async function refreshMe(home = true) {
  if (!me) return;
  try { start(await api("/app/me"), home); } catch { /* 401 đã đưa về đăng nhập */ }
}

$("login-form").addEventListener("submit", onLogin);
// Đăng nhập nhanh: vẫn gửi mật khẩu qua /app/login như người dùng gõ tay.
document.querySelectorAll("#quick button").forEach((b) => b.addEventListener("click", () => {
  $("lg-user").value = b.dataset.user;
  $("lg-pass").value = b.dataset.user + "123";
  $("login-form").requestSubmit();
}));
$("logout").addEventListener("click", logout);
$("load").addEventListener("click", () => refreshMe(false));
$("share-form").addEventListener("submit", onShare);
$("tk-use").addEventListener("click", useTicket);
setInterval(healthCheck, 3000);
document.querySelectorAll("#tabs button").forEach((b) => b.addEventListener("click", () => tab(b.dataset.tab)));

healthCheck().then(() => {
  if (token()) {
    me = {};
    refreshMe().then(() => { if (!me?.user) logout(); });
  } else {
    logout();
  }
});


function openLab(name) {
  for (const button of document.querySelectorAll("[data-lab]")) {
    const id = button.dataset.lab;
    button.setAttribute("aria-pressed", String(id === name));
    if (id !== "overview") $(id).hidden = id !== name;
  }
}
for (const button of document.querySelectorAll("[data-lab]")) {
  button.onclick = () => openLab(button.dataset.lab);
}

function tile(label, value, note) {
  const card = el("div");
  card.append(el("span", "", label), el("strong", "", value), el("small", "", note));
  return card;
}

function drawArchive(n) {
  $("disks").replaceChildren(...latest.nodes.map(x => x.reachable ?
    tile(x.node_id + " · " + x.storage, x.audit.length + " bản ghi",
      (x.audit.valid ? "Chuỗi hợp lệ" : "Đứt tại #" + x.audit.broken_at) + " · " + x.incidents.length + " sự cố") :
    tile(x.node_id, "Ngoại tuyến", "Chưa đọc được dữ liệu")));
  $("alerts-heading").textContent = "Cảnh báo gần nhất · " + n.node_id;
  $("recent").replaceChildren(...(n.last_alerts || []).slice().reverse().map(a =>
    el("div", "lab-row", [new Date(a.received*1000).toLocaleString("vi-VN"), a.reporter, a.kind, a.source, a.evidence].join(" · "))));
  if (!$("recent").childElementCount) $("recent").textContent = n.reachable ? "Chưa có cảnh báo." : "Nút đang ngừng phục vụ.";
}

let trial = null;
function resetTrial() {
  trial = null;
  $("merge").disabled = true;
  $("branches").replaceChildren();
  $("winners").replaceChildren();
  $("trial-info").textContent = "Thử đổi điểm A cao hơn B để kiểm tra cách phân xử.";
}
$("branch-form").oninput = resetTrial;
async function conduct(merge) {
  const form = $("branch-form");
  if (!merge) resetTrial();
  const session = token();
  for (const e of form.elements) e.disabled = true;
  $("trial-info").textContent = merge ? "Đang xác minh hai chữ ký tại từng nút…" : "Đang ghi hai bản độc lập…";
  try {
    if (!merge) {
      trial = await api("/app/admin/conflict", "POST", {a:$("score-a").valueAsNumber, b:$("score-b").valueAsNumber});
      $("branches").replaceChildren(...trial.branches.map(({payload:p}) =>
        tile(p.node + " · Bob", display(p.score), "Đã ký · phiên bản " + p.version)));
      $("trial-info").textContent = "Hai điểm khác nhau cùng phiên bản. Bấm Đồng bộ bản thử để đối chiếu kết quả.";
    } else {
      const out = await api("/app/admin/merge", "POST", trial);
      $("winners").replaceChildren(...out.results.map(r => tile(r.node, display(r.score), "Nhận từ " + r.source)));
      $("trial-info").textContent = "Ba nút đã hợp nhất. Khi trùng phiên bản, node-b đứng sau node-a theo thứ tự mã nên B thắng, kể cả khi điểm B thấp hơn.";
      trial = null;
    }
  } catch (e) { $("trial-info").textContent = e.message; }
  finally {
    for (const e of form.elements) e.disabled = false;
    if (session !== token()) resetTrial();
    $("merge").disabled = !trial;
  }
}
$("branch-form").onsubmit = e => { e.preventDefault(); conduct(false); };
$("merge").onclick = () => conduct(true);

$("ids-form").onsubmit = async e => {
  e.preventDefault();
  const labels = {TP:"Phát hiện đúng", FP:"Báo nhầm", FN:"Bỏ sót", TN:"Bình thường đúng"};
  const pct = n => n == null ? "không xác định" : (100*n).toLocaleString("vi-VN",{maximumFractionDigits:1}) + "%";
  $("counts").replaceChildren();
  $("samples").hidden = true;
  try {
    const result = await api("/app/admin/evaluate", "POST", {threshold:$("threshold").valueAsNumber});
    $("quality").textContent = "Ngưỡng " + result.threshold + " lần  ·  Precision " + pct(result.precision) + "  ·  Recall " + pct(result.recall);
    $("counts").replaceChildren(...Object.entries(labels).map(([k,v]) => tile(k, result.counts[k], v)));
    $("cases").replaceChildren(...result.samples.map(s =>
      el("div","lab-row",s.name + " · " + s.denied + " lần bị từ chối · Nhãn " +
        (s.expected ? "bất thường" : "bình thường") + " · " + s.label)));
    $("samples").hidden = false;
  } catch (err) { $("quality").textContent = err.message; }
};
