const API_BASE = "https://ideal-generation.onrender.com";
const state = {
  accessToken: localStorage.getItem("ig_access_token"),
  refreshToken: localStorage.getItem("ig_refresh_token"),
  username: localStorage.getItem("ig_username"),
  season: "",
  sort: "newest",
  offset: 0,
  limit: 20,
  search: "",
  posts: [],
  topics: [],
  authMode: "login",
  currentView: (location.hash.slice(1) || localStorage.getItem("ig_current_view") || "feed"),
  pmBalance: null,
  hiddenCommunities: JSON.parse(localStorage.getItem("ig_hidden_communities") || "[]"),
  density: localStorage.getItem("ig_density") || "comfortable"
};

const $ = (selector) => document.querySelector(selector);
const postFeed = $("#postFeed");
const feedStatus = $("#feedStatus");

function escapeHtml(value = "") {
  return String(value).replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
  }[char]));
}

function avatarForUser(name, apiAvatar = null, className = "") {
  let src = null;
  if (typeof apiAvatar === "string" && /^avatar-\d{2,}$/.test(apiAvatar)) src = `assets/avatars/${apiAvatar}.svg`;
  else if (typeof apiAvatar === "string" && (apiAvatar.startsWith("https://") || /^assets\/avatars\/avatar-\d+\.svg$/.test(apiAvatar))) src = apiAvatar;
  else if (state.username && name === state.username) {
    const chosen = localStorage.getItem(`ig_v2_avatar_${state.username}`) || "avatar-01";
    if (/^avatar-\d{2,}$/.test(chosen)) src = `assets/avatars/${chosen}.svg`;
  }
  return src
    ? `<img class="${className}" src="${escapeHtml(src)}" alt="Аватар ${escapeHtml(name)}">`
    : `<span class="${className} avatar-fallback" aria-hidden="true">${escapeHtml(String(name || "?").slice(0, 1).toUpperCase())}</span>`;
}

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body && !(options.body instanceof FormData)) headers["Content-Type"] = "application/json";
  if (state.accessToken) headers.Authorization = `Bearer ${state.accessToken}`;
  let response = await fetch(`${API_BASE}${path}`, { ...options, headers });

  // При истечении access token пробуем один раз обновить пару токенов.
  if (response.status === 401 && state.refreshToken && !options._retried && path !== "/refresh") {
    const refreshResponse = await fetch(`${API_BASE}/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: state.refreshToken })
    });
    if (refreshResponse.ok) {
      const tokens = await refreshResponse.json();
      saveTokens(tokens);
      return api(path, { ...options, _retried: true });
    }
  }
  const raw = await response.text();
  let data = null;
  try { data = raw ? JSON.parse(raw) : null; } catch { data = raw; }
  if (!response.ok) {
    const message = data?.detail || `Ошибка API (${response.status})`;
    throw new Error(message);
  }
  return data;
}

function saveTokens(tokens) {
  state.accessToken = tokens.access_token;
  state.refreshToken = tokens.refresh_token;
  localStorage.setItem("ig_access_token", tokens.access_token);
  localStorage.setItem("ig_refresh_token", tokens.refresh_token);
}
function setUser(username) {
  state.username = username;
  if (username) localStorage.setItem("ig_username", username);
  else localStorage.removeItem("ig_username");
  $("#sidebarUsername").textContent = username || "Гость";
  $("#sidebarAvatar").innerHTML = avatarForUser(username || "?");
  const headerAvatar = $("#headerUserAvatar");
  if (headerAvatar) headerAvatar.innerHTML = username ? avatarForUser(username) : "";
  $("#sidebarStatus").textContent = username ? "В сети" : "Не авторизован";
  $("#topAuth").textContent = username ? "Выйти" : "Войти";
  $("#openAuth").title = username ? "Выйти из аккаунта" : "Войти или зарегистрироваться";
}
function showToast(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 2600);
}
function showError(message) {
  feedStatus.textContent = message;
  feedStatus.classList.remove("success");
}
function seasonQuery() {
  return state.season ? `&season=${encodeURIComponent(state.season)}` : "";
}

const COMMUNITY_ITEMS = [
  { id: "ideal-world", name: "Идеальный мир", season: "Идеальный мир", label: "#ИдеальныйМир" },
  { id: "new-generation", name: "Новое поколение", season: "Новое поколение", label: "#НовоеПоколение" },
  { id: "theories", name: "Теории", season: "", label: "#Теории" }
];

function saveHiddenCommunities() {
  localStorage.setItem("ig_hidden_communities", JSON.stringify(state.hiddenCommunities));
}

function renderCommunitySettings() {
  COMMUNITY_ITEMS.forEach(community => {
    const row = document.querySelector(`[data-community-row="${community.id}"]`);
    if (row) row.hidden = state.hiddenCommunities.includes(community.id);
  });

  const hiddenList = $("#hiddenCommunityList");
  const hiddenPanel = $("#hiddenCommunities");
  hiddenList.innerHTML = "";

  const hiddenItems = COMMUNITY_ITEMS.filter(item => state.hiddenCommunities.includes(item.id));
  hiddenPanel.hidden = hiddenItems.length === 0;

  hiddenItems.forEach(item => {
    const restoreButton = document.createElement("button");
    restoreButton.className = "restore-community";
    restoreButton.type = "button";
    restoreButton.textContent = `＋ ${item.label}`;
    restoreButton.addEventListener("click", () => {
      state.hiddenCommunities = state.hiddenCommunities.filter(id => id !== item.id);
      saveHiddenCommunities();
      renderCommunitySettings();
      showToast(`Сообщество «${item.name}» возвращено`);
    });
    hiddenList.appendChild(restoreButton);
  });

  const manageButton = $("#manageCommunities");
  manageButton.title = hiddenItems.length
    ? `Управлять сообществами · скрыто: ${hiddenItems.length}`
    : "Управлять сообществами";
}

function hideCommunity(id) {
  if (!state.hiddenCommunities.includes(id)) {
    state.hiddenCommunities.push(id);
    saveHiddenCommunities();
    renderCommunitySettings();
    const community = COMMUNITY_ITEMS.find(item => item.id === id);
    if (community && state.season === community.season) setSeason("");
    showToast("Сообщество скрыто. Его можно вернуть через ⚙.");
  }
}

async function loadTopics() {
  try {
    state.topics = await api("/topics?limit=100&sort=oldest");
    renderTopicChips();
    const select = $("#topicSelect");
    select.innerHTML = state.topics.length
      ? state.topics.map(topic => `<option value="${topic.id}">${escapeHtml(topic.season)} — ${escapeHtml(topic.title)}</option>`).join("")
      : '<option value="">Темы пока не созданы</option>';
  } catch (error) {
    $("#topicSelect").innerHTML = '<option value="">Не удалось загрузить темы</option>';
    console.error("Topics:", error);
  }
}

async function loadPosts(append = false) {
  if (!append) {
    state.offset = 0;
    state.posts = [];
    postFeed.innerHTML = "";
  }
  feedStatus.textContent = "Загружаем публикации...";
  try {
    const params = new URLSearchParams({
      limit: String(state.limit),
      offset: String(state.offset),
      sort: state.sort === "popular" ? "newest" : state.sort
    });
    if (state.season) params.set("season", state.season);
    if (state.search.trim()) params.set("q", state.search.trim());
    const posts = await api(`/posts?${params.toString()}`);
    state.posts = append ? [...state.posts, ...posts] : posts;
    renderPosts(posts, append);
    renderLatestPosts(state.posts);
    feedStatus.textContent = posts.length ? "" : "Здесь пока тихо. Создай первую публикацию!";
    $("#loadMore").hidden = posts.length < state.limit;
  } catch (error) {
    showError(`Не удалось загрузить ленту: ${error.message}. Проверь, запущен ли FastAPI.`);
    $("#loadMore").hidden = true;
  }
}

function renderPosts(posts, append = false) {
  if (!append) postFeed.innerHTML = "";
  postFeed.className = "post-feed density-" + state.density;
  if (!posts.length && !append) {
    postFeed.innerHTML = '<div class="empty-state"><strong>Пока нет публикаций</strong>Стань первым, кто начнёт разговор в этом мире.</div>';
    return;
  }
  posts.forEach(post => postFeed.insertAdjacentHTML("beforeend", postCard(post)));
}

function postCard(post) {
  const author = post.author || post.username || "Участник";
  const authorAvatar = avatarForUser(author, post.author_avatar || post.author_avatar_id, "post-avatar-image");
  const season = post.season || "Сообщество";
  const title = escapeHtml(post.title || "Без названия");
  const body = escapeHtml(post.body || "");
  const spoiler = Boolean(post.is_spoiler);
  const image = post.image_url ? `<img class="post-media" src="${escapeHtml(post.image_url)}" alt="Изображение публикации" loading="lazy" onerror="this.remove()">` : "";
  const video = post.video_url ? `<p><a class="post-action" href="${escapeHtml(post.video_url)}" target="_blank" rel="noreferrer">▶ Открыть видео</a></p>` : "";
  const likes = Number(post.likes || 0);
  const dislikes = Number(post.dislikes || 0);
  const comments = Number(post.comments_count || 0);
  return `<article class="post-card" data-post-id="${post.id}">
    <div class="vote-column">
      <button class="vote-button vote-up" data-reaction="1" title="Нравится" aria-label="Нравится">▲ <span>${likes}</span></button>
      <span class="vote-count" title="Суммарный рейтинг">${likes - dislikes}</span>
      <button class="vote-button vote-down" data-reaction="-1" title="Не нравится" aria-label="Не нравится">▼ <span>${dislikes}</span></button>
    </div>
    <div class="post-main">
      <div class="post-topline"><span class="subreddit-dot">${escapeHtml(season[0] || "И")}</span>${authorAvatar}<span class="post-author">u/${escapeHtml(author)}</span><span>·</span><span>${formatDate(post.created_at)}</span></div>
      <div class="post-content-row">
        <div class="post-copy">
          <h3 class="post-title"><button class="post-open-title" data-open-post="${post.id}">${title}</button></h3>
          <span class="post-category">${escapeHtml(season)}</span>
          ${spoiler ? `<div class="spoiler-box" data-spoiler>⚠ Спойлер — нажми, чтобы показать текст</div><div class="post-body" hidden>${body}</div>` : `<div class="post-body">${body}</div>`}
          ${video}
          <div class="post-actions">
            <button class="post-action comment-action" data-comments>▢ ${comments} комментариев</button>
            <button class="post-action" data-share>↗ Поделиться</button>
            <button class="post-action" data-save>♧ Сохранить</button>
          </div>
        </div>
        ${image ? `<div class="post-image-wrap">${image}</div>` : ""}
      </div>
      <div class="comments-box"><div class="comments-list">Загрузка комментариев...</div><form class="comment-form"><input name="body" maxlength="2000" placeholder="Написать комментарий..." required><button>Отправить</button></form></div>
    </div>
  </article>`;
}
function renderLatestPosts(posts) {
  const container = $("#latestPosts");
  if (!container) return;
  const latest = [...posts].slice(0, 4);
  container.innerHTML = latest.length ? latest.map(post => `
    <div class="latest-post">
      <strong>${escapeHtml(post.title || "Без названия")}</strong>
      <span>u/${escapeHtml(post.author || post.username || "Участник")} · ${formatDate(post.created_at)}</span>
    </div>`).join("") : '<p class="muted-small">Пока нет публикаций.</p>';
}
function renderTopicChips() {
  const container = $("#topicChips");
  if (!container || !state.topics.length) return;
  const labels = [...new Set(state.topics.map(topic => topic.title).filter(Boolean))].slice(0, 8);
  container.innerHTML = labels.map(label => `<span class="topic-chip">#${escapeHtml(label.replace(/\\s+/g, ""))}</span>`).join("");
}
function formatDate(value) {
  if (!value) return "недавно";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "недавно" : date.toLocaleDateString("ru-RU", { day: "numeric", month: "short" });
}
function requireAuth() {
  if (!state.accessToken) {
    openModal("authModal");
    showToast("Сначала войди или зарегистрируйся");
    return false;
  }
  return true;
}
function openModal(id) { $(`#${id}`).hidden = false; }
function closeModal(id) { $(`#${id}`).hidden = true; }

async function loadComments(postId, box) {
  const list = box.querySelector(".comments-list");
  try {
    const comments = await api(`/posts/${postId}/comments?limit=50&sort=oldest`);
    list.innerHTML = comments.length
      ? comments.map(comment => { const author=comment.author || comment.username || "Участник"; return `<div class="comment-row">${avatarForUser(author,comment.author_avatar || comment.author_avatar_id,"comment-avatar-image")}<strong>${escapeHtml(author)}</strong>${escapeHtml(comment.body)}</div>`; }).join("")
      : '<div class="comment-row">Комментариев пока нет. Начни обсуждение!</div>';
  } catch (error) { list.textContent = `Не удалось загрузить комментарии: ${error.message}`; }
}

function sharonStorageKey(){return "ig_sharon_state_"+(state.username||"guest");}
function saveSharonState(){
  localStorage.setItem(sharonStorageKey(),JSON.stringify({hp:sharonHp,mood:sharonMood,clicks:sharonClicks}));
}
function loadSharonState(){
  try{const saved=JSON.parse(localStorage.getItem(sharonStorageKey())||"{}");sharonHp=Math.max(0,Math.min(100,Number(saved.hp??100)));sharonMood=saved.mood||"calm";sharonClicks=Math.max(0,Number(saved.clicks||0));}catch{sharonHp=100;sharonMood="calm";sharonClicks=0;}
}
async function loadPm(){
  const balance=$("#pmBalance"),message=$("#clickerMessage");
  if(!balance)return;
  if(!state.accessToken){balance.textContent="—";if(message)message.textContent="Войди в аккаунт, чтобы копить ПМ.";return;}
  const cached=localStorage.getItem("ig_pm_balance_"+(state.username||""));
  balance.textContent=cached===null?"—":Number(cached).toLocaleString("ru-RU");
  if(message)message.textContent=cached===null?"Баланс обновится после первого клика.":"Баланс сохранён. Первоначальная материя — твоя валюта.";
}
let sharonHp=100,sharonLastClick=0,sharonBurst=0,sharonHealTimer=null,sharonMood="calm",sharonClicks=0,sharonMoodTimer=null;
const SHARON_MOODS={
  exhausted:{label:"Обессиленная",message:"Шэрон совсем обессилела. Ей нужно восстановиться."},
  calm:{label:"Спокойная",message:"Шэрон спокойно отдыхает на полянке."},
  happy:{label:"Радостная",message:"Шэрон рада тебя видеть!"},
  surprised:{label:"Удивлённая",message:"Ого! Шэрон удивилась твоей скорости."},
  tired:{label:"Уставшая",message:"Шэрон устала. Дай ей немного передохнуть."},
  hurt:{label:"Обиженная",message:"Шэрон обиделась. Пожалуйста, будь аккуратнее."},
  scared:{label:"Испуганная",message:"Шэрон испугалась. Ей нужна передышка."}
};
function sharonImageName(mood){
 const names={calm:"calm",happy:"happy",surprised:"surprised",tired:"tired",hurt:"offended",scared:"scared",exhausted:"exhausted"};
 return names[mood]||"calm";
}
function facePortraitImage(){
 return '<img class="sharon-face-image" id="sharonFacePortrait" src="assets/sharon/calm.png" alt="Лицо Шэрон">';
}
function syncSharonArtwork(){
 const name=sharonImageName(sharonMood),src="assets/sharon/"+name+".png";
 const main=$("#sharonMainImage"),face=$("#sharonFacePortrait");
 if(main&&main.dataset.mood!==sharonMood){main.dataset.mood=sharonMood;main.classList.add("is-changing");const next=new Image();next.onload=()=>{main.src=src;requestAnimationFrame(()=>main.classList.remove("is-changing"));};next.onerror=()=>main.classList.remove("is-changing");next.src=src;}
 if(face&&face.dataset.mood!==sharonMood){face.dataset.mood=sharonMood;face.classList.add("is-changing");const nextFace=new Image();nextFace.onload=()=>{face.src=src;requestAnimationFrame(()=>face.classList.remove("is-changing"));};nextFace.onerror=()=>face.classList.remove("is-changing");nextFace.src=src;}
}

function updateSharonHealth(){
 const bar=$("#sharonHpBar"),label=$("#sharonHpText"),stage=document.querySelector(".clicker-showcase");
 if(bar)bar.style.width=sharonHp+"%";
 if(label)label.textContent=sharonHp+" / 100";
 if(stage)stage.classList.toggle("sharon-critical",sharonHp<=20);
 const mood=SHARON_MOODS[sharonMood]||SHARON_MOODS.calm;
 const hpMood=$("#sharonMoodLabel");if(hpMood)hpMood.textContent=mood.label;
 syncSharonArtwork();
 const moodText=$("#sharonMood");if(moodText)moodText.textContent=mood.message;
 document.querySelectorAll("[data-sharon-mood]").forEach(el=>el.classList.toggle("active",el.dataset.sharonMood===sharonMood));
 const goalBar=document.querySelector(".daily-progress i"),goalText=document.querySelector(".clicker-daily-goal p"),goalCount=document.querySelector(".clicker-daily-goal small");const progress=Math.min(100,Math.round(sharonClicks/1000*100));if(goalBar)goalBar.style.width=progress+"%";if(goalText)goalText.textContent="Добудь 1 000 ПМ · "+sharonClicks.toLocaleString("ru-RU")+" / 1 000";if(goalCount)goalCount.textContent=progress>=100?"Цель выполнена! Награда +100 ПМ":"Прогресс: "+progress+"% · Награда +100 ПМ";
}
function setSharonMood(mood,message,temporary=false){
 sharonMood=SHARON_MOODS[mood]?mood:"calm";
 const stage=document.querySelector(".clicker-showcase");
 if(stage){stage.dataset.mood=sharonMood;stage.classList.remove("sharon-hit");if(mood==="hurt"||mood==="scared"){void stage.offsetWidth;stage.classList.add("sharon-hit");}}
 const bubble=$("#sharonSpeech");if(bubble&&message)bubble.textContent=message;
 updateSharonHealth();saveSharonState();
 if(sharonMoodTimer)clearTimeout(sharonMoodTimer);
 if(temporary)sharonMoodTimer=setTimeout(()=>refreshSharonMood(),1900);
}
function refreshSharonMood(){
 const now=Date.now();
 if(sharonHp<=0)setSharonMood("exhausted","Шэрон совсем обессилела. Ей нужно восстановиться.");
 else if(sharonHp<=0)setSharonMood("exhausted",SHARON_MOODS.exhausted.message);
 else if(sharonHp<=15)setSharonMood("scared",SHARON_MOODS.scared.message);
 else if(sharonHp<=35)setSharonMood("hurt",SHARON_MOODS.hurt.message);
 else if(sharonHp<=60)setSharonMood("tired",SHARON_MOODS.tired.message);
 else if(now-sharonLastClick<1800)setSharonMood("happy",SHARON_MOODS.happy.message);
 else setSharonMood("calm",SHARON_MOODS.calm.message);
}
function hurtSharon(){
 if(sharonHp<=0)return false;
 const now=Date.now();sharonBurst=now-sharonLastClick<900?sharonBurst+1:1;sharonLastClick=now;
 sharonHp=Math.max(0,sharonHp-1);sharonClicks+=1;updateSharonHealth();saveSharonState();
 if(sharonHp<=15)setSharonMood("scared",SHARON_MOODS.scared.message);
 else if(sharonHp<=35)setSharonMood("hurt",SHARON_MOODS.hurt.message);
 else if(sharonHp<=60)setSharonMood("tired",SHARON_MOODS.tired.message);
 else if(sharonBurst>=3)setSharonMood("surprised",SHARON_MOODS.surprised.message,true);
 else setSharonMood("happy",SHARON_MOODS.happy.message,true);
 const damage=$("#sharonDamageFloat");if(damage){damage.textContent="−1";damage.classList.remove("show");void damage.offsetWidth;damage.classList.add("show");}
 const art=document.querySelector(".clicker-art-panel");if(art){art.classList.remove("is-hit");void art.offsetWidth;art.classList.add("is-hit");}
 return true;
}
function startSharonRecovery(){if(sharonHealTimer||sharonHp>0)return;const button=$("#clickSharon");if(button)button.disabled=true;sharonHealTimer=setInterval(()=>{sharonHp=Math.min(100,sharonHp+1);updateSharonHealth();saveSharonState();if(sharonHp>15)setSharonMood("hurt",SHARON_MOODS.hurt.message);if(sharonHp===100){clearInterval(sharonHealTimer);sharonHealTimer=null;if(button)button.disabled=false;refreshSharonMood();}},1000);}
function startSharonIdle(){
 if(window.sharonIdleTimer)clearInterval(window.sharonIdleTimer);
 window.sharonIdleTimer=setInterval(()=>{if(!document.querySelector(".clicker-showcase"))return;if(Date.now()-sharonLastClick>7000)refreshSharonMood();},1200);
}
async function clickSharon(){
 if(!requireAuth())return;
 if(sharonHp<=0){showToast("Шэрон нужно восстановиться. Подожди немного.");return;}
 const button=$("#clickSharon");if(!button||button.disabled)return;
 hurtSharon();button.classList.add("is-clicked");setTimeout(()=>button.classList.remove("is-clicked"),180);
 button.disabled=true;
 try{
  const result=await api("/clicker/click",{method:"POST"});
  if(result.pm_balance!==undefined){$("#pmBalance").textContent=Number(result.pm_balance).toLocaleString("ru-RU");localStorage.setItem("ig_pm_balance_"+(state.username||""),String(result.pm_balance));}
  $("#clickerMessage").textContent="Получена первоначальная материя. Шэрон получила 1 урон.";
  showToast("+1 ПМ");
 }catch(error){sharonHp=Math.min(100,sharonHp+1);sharonClicks=Math.max(0,sharonClicks-1);saveSharonState();updateSharonHealth();showToast(error.message);}
 finally{button.disabled=false;if(sharonHp<=0)startSharonRecovery();}
}
async function submitAuth(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const payload = { username: form.get("username"), password: form.get("password") };
  const message = $("#authMessage");
  message.textContent = "Подождите...";
  message.classList.remove("success");
  try {
    if (state.authMode === "register") {
      await api("/register", { method: "POST", body: JSON.stringify(payload) });
      message.textContent = "Аккаунт создан. Теперь войди.";
      message.classList.add("success");
      setAuthMode("login");
      return;
    }
    const tokens = await api("/login", { method: "POST", body: JSON.stringify(payload) });
    saveTokens(tokens);
    setUser(payload.username);
    closeModal("authModal");
    event.currentTarget.reset();
    await loadPm();
    showToast("Ты успешно вошёл!");
    await loadPosts();
  } catch (error) { message.textContent = error.message; }
}
function setAuthMode(mode) {
  state.authMode = mode;

  $("#authTitle").textContent =
    mode === "login" ? "Войти в сообщество" : "Создать аккаунт";

  $("#authSubmit").textContent =
    mode === "login" ? "Войти" : "Зарегистрироваться";

  const passwordInput = $("#authForm input[name=password]");

  passwordInput.autocomplete =
    mode === "login" ? "current-password" : "new-password";

  passwordInput.minLength = mode === "login" ? 1 : 8;

  document.querySelectorAll("[data-auth-mode]").forEach(button => {
    button.classList.toggle(
      "active",
      button.dataset.authMode === mode
    );
  });

  $("#authMessage").textContent = "";
}
async function logout() {
  try { if (state.accessToken) await api("/logout", { method: "POST" }); } catch (error) { console.warn(error); }
  state.accessToken = null; state.refreshToken = null;
  localStorage.removeItem("ig_access_token"); localStorage.removeItem("ig_refresh_token");
  setUser(null); await loadPm(); showToast("Ты вышел из аккаунта.");
}

function setSeason(season) {
  state.season = season;
  document.querySelectorAll("[data-season]").forEach(el => el.classList.toggle("active", el.dataset.season === season));
  $("#activeFilter").hidden = !season;
  $("#activeFilter").textContent = season ? `Фильтр мира: ${season} ×` : "";
  loadPosts();
}
function setView(view) {
  state.currentView = view;
  localStorage.setItem("ig_current_view", view);
  history.replaceState(null, "", location.pathname + location.search + "#" + view);
  const titles = {feed:"Лента",discover:"Новое",popular:"Популярное",questions:"Обсуждения",theories:"Теории",creative:"Творчество",polls:"Опросы",quizzes:"Викторины",shop:"Магазин",clicker:"Кликер Шэрон",seasons:"Сезоны",rules:"Правила сообщества",help:"Помощь",feedback:"Обратная связь"};
  $("#currentSection").textContent = titles[view] || "Лента";
  document.querySelectorAll("[data-view]").forEach(el => el.classList.toggle("active", el.dataset.view === view));
  if (["clicker","shop","polls","quizzes","seasons","rules","help","feedback"].includes(view)) {
    $("#feedContent").hidden = true; $("#featurePanel").hidden = false; renderFeature(view); $("#featurePanel").insertAdjacentHTML("afterbegin", '<button type="button" class="feature-window-close" id="closeFeatureWindow">← Вернуться на сайт</button>'); return;
  }
  $("#featurePanel").hidden = true; $("#feedContent").hidden = false;
  if (["questions","theories","creative"].includes(view)) { const term={questions:"вопрос",theories:"теория",creative:"творч"}[view];state.search=term;$("#searchInput").value=term; }
  else if(view==="popular"){state.sort="popular";}
  else if(view==="feed"||view==="discover"){state.search="";$("#searchInput").value="";}
  loadPosts();
}
async function renderFeature(view) {
  const panel=$("#featurePanel");
  if(view==="clicker"){
    loadSharonState();
    panel.innerHTML='<div class="feature-heading clicker-title"><span>МИНИ-ИГРА</span><h1>Кликер Шэрон</h1><p>Помоги Шэрон добывать первоначальную материю, но следи за её состоянием.</p></div><div class="clicker-showcase" data-mood="calm"><div class="clicker-art-panel"><img id="sharonMainImage" data-mood="calm" src="assets/sharon/calm.png" alt="Шэрон из Последней Реальности" class="clicker-art-character"><div class="clicker-speech-bubble" id="sharonSpeech">Шэрон рада тебя видеть! <span>♡</span></div></div><section class="clicker-stage"><div class="clicker-balance-label">ТВОЙ БАЛАНС</div><div class="pm-balance large"><span class="pm-crystal">◆</span><strong id="pmBalance">—</strong><small>ПМ</small></div><div class="sharon-health"><div class="sharon-health-top"><span>СОСТОЯНИЕ ШЭРОН</span><b id="sharonHpText">100 / 100</b></div><div class="sharon-health-track"><i id="sharonHpBar"></i></div></div><div class="sharon-face-card"><div class="sharon-face-heading"><span>СЕЙЧАС ШЭРОН</span><b id="sharonMoodLabel">Спокойная</b></div><div class="sharon-face-portrait">'+facePortraitImage()+'</div><p id="sharonMood">Шэрон спокойно отдыхает на полянке.</p><span id="sharonDamageFloat" class="sharon-damage-float">−1</span></div><button class="sharon-button" id="clickSharon"><span class="click-pointer">✦</span><strong>Клик!</strong><small>+1 ПМ · −1 здоровье</small></button><div class="clicker-stats"><div><span>✦</span><small>ЗА КЛИК</small><b>+1 ПМ</b></div><div><span>♡</span><small>ЗДОРОВЬЕ</small><b>−1 / клик</b></div></div><div class="clicker-moods"><b>НАСТРОЕНИЕ ШЭРОН</b><button type="button" data-sharon-mood="calm" disabled>☺<small>Спокойная</small></button><button type="button" data-sharon-mood="happy" disabled>♡<small>Радостная</small></button><button type="button" data-sharon-mood="surprised" disabled>！<small>Удивлённая</small></button><button type="button" data-sharon-mood="tired" disabled>☾<small>Уставшая</small></button><button type="button" data-sharon-mood="hurt" disabled>♡<small>Обиженная</small></button><button type="button" data-sharon-mood="scared" disabled>!<small>Испуганная</small></button></div><p class="muted-small" id="clickerMessage"></p></section><section class="clicker-shop"><div class="clicker-shop-heading"><span>✧</span><div><h2>Магазин</h2><p>Улучши свои возможности</p></div></div><div class="clicker-shop-tabs"><span class="active">Бустеры</span><span>Аксессуары</span><span>Скины</span><span>Особые</span></div><div id="clickerShopItems" class="shop-grid compact">Загрузка...</div><div class="clicker-daily-goal"><b>✥　Ежедневная цель</b><p>Добудь 1 000 ПМ</p><div class="daily-progress"><i></i></div><small>Награда: +100 ПМ</small></div><a class="clicker-shop-link" href="#" data-view="shop">Открыть весь магазин →</a></section></div>';
    await loadPm();await loadShopItems("#clickerShopItems");updateSharonHealth();refreshSharonMood();document.querySelectorAll(".clicker-showcase img").forEach(img=>{const moodNames=["calm","happy","surprised","tired","offended","scared","exhausted"];moodNames.forEach(name=>{const preload=new Image();preload.src="assets/sharon/"+name+".png";});});startSharonIdle();if(sharonHp<=0)startSharonRecovery();return;
  }
  if(view==="shop"){
    panel.innerHTML='<div class="feature-heading"><span>ЗА ПМ</span><h1>Магазин</h1><p>Покупай предметы и аксессуары за первоначальную материю.</p></div><div class="shop-toolbar"><button class="feature-tab active" data-shop-tab="catalog">Каталог</button><button class="feature-tab" data-shop-tab="inventory">Мой инвентарь</button></div><div id="shopContent" class="shop-grid">Загрузка...</div>';
    await loadShopItems("#shopContent");return;
  }
  if(view==="seasons"){
    const s=[["Идеальный мир",1,"Главный мир и его события.","season-gold"],["Новое поколение",2,"Персонажи и события нового поколения.","season-orange"],["Теории и лор",3,"Тайны, версии и разборы сюжета.","season-purple"],["Фан-арт",4,"Рисунки и визуальные работы участников.","season-pink"],["Обсуждения",5,"Вопросы и разговоры о сезонах.","season-blue"],["Викторины",6,"Проверь, насколько хорошо знаешь лор.","season-green"],["Видео",7,"Ролики, нарезки и любимые моменты.","season-red"],["Фан-творчество",8,"Истории, идеи и творчество сообщества.","season-violet"]];
    panel.innerHTML='<div class="feature-heading"><span>ОТКРОЙ СВОЙ МИР</span><h1>Сезоны и темы</h1><p>Выбирай направление и смотри публикации сообщества. Карточки работают как фильтры ленты.</p></div><div class="season-grid">'+s.map(x=>'<button class="season-tile '+x[3]+'" data-season-tile="'+x[0]+'"><span class="season-rank">'+x[1]+'</span><span class="season-name">'+x[0]+'</span><small>'+x[2]+'</small><b>Открыть →</b></button>').join("")+'</div>';return;
  }
  if (view === "polls") {
    panel.innerHTML = `
      <div class="feature-heading"><span>ГОЛОС СООБЩЕСТВА</span><h1>Опросы</h1><p>Узнай мнение участников или создай собственное голосование.</p></div>
      <section class="feature-card">
        <button class="form-submit" id="openPollCreate">＋ Создать опрос</button>
        <form id="pollCreateForm" hidden>
          <label>Название<input name="title" minlength="3" maxlength="200" required placeholder="Например, Любимый сезон"></label>
          <label>Вопрос<textarea name="question" minlength="5" maxlength="1000" required placeholder="Какой сезон тебе понравился больше всего?"></textarea></label>
          <label>Варианты ответов<textarea name="options" rows="4" required placeholder="Идеальный мир&#10;Новое поколение"></textarea></label>
          <small class="muted-small">Каждый вариант — с новой строки (от 2 до 10).</small>
          <label class="inline-check"><input type="checkbox" name="multiple"> Разрешить несколько ответов</label>
          <label class="inline-check"><input type="checkbox" name="change" checked> Разрешить менять голос</label>
          <label>Дата окончания (необязательно)<input type="datetime-local" name="expires_at"></label>
          <button class="form-submit" type="submit">Опубликовать опрос</button><p id="pollMessage" class="form-message"></p>
        </form>
      </section>
      <section class="feature-card"><div class="catalog-heading"><h2>Все опросы</h2><button class="text-button" id="refreshPolls">Обновить</button></div><div id="pollCatalog">Загрузка опросов...</div></section>
      <section id="pollDetail" class="feature-card" hidden><div id="pollInteractive"></div></section>`;
    loadPollCatalog(); return;
  }
  if (view === "quizzes") {
    panel.innerHTML = `
      <div class="feature-heading"><span>ПРОВЕРЬ СЕБЯ</span><h1>Викторины</h1><p>Выбирай викторину сообщества или создай свою.</p></div>
      <section class="feature-card">
        <button class="form-submit" id="openQuizCreate">＋ Создать викторину</button>
        <form id="quizCreateForm" hidden>
          <label>Название<input name="title" minlength="3" maxlength="200" required placeholder="Например, Знаток Идеального мира"></label>
          <label>Описание<textarea name="description" rows="3" placeholder="О чём эта викторина?"></textarea></label>
          <button class="form-submit" type="submit">Создать викторину</button><p id="quizCreated" class="form-message"></p>
        </form>
        <form id="quizQuestionForm" hidden>
          <input type="hidden" name="quiz_id">
          <h3>Добавить вопрос</h3>
          <label>Текст вопроса<input name="question_text" required placeholder="Введи вопрос"></label>
          <label>Варианты ответов<textarea name="options" rows="4" required placeholder="Первый вариант&#10;Второй вариант&#10;Третий вариант"></textarea></label>
          <label>Номер правильного ответа<input name="correct_option" type="number" min="1" value="1" required></label>
          <button class="form-submit" type="submit">Добавить вопрос</button><p id="quizQuestionMessage" class="form-message"></p>
        </form>
      </section>
      <section class="feature-card"><div class="catalog-heading"><h2>Каталог викторин</h2><button class="text-button" id="refreshQuizzes">Обновить</button></div><div id="quizCatalog">Загрузка викторин...</div></section>
      <section class="feature-card" id="quizPlay" hidden></section>`;
    loadQuizCatalog(); return;
  }
  panel.innerHTML='<div class="feature-heading"><span>СООБЩЕСТВО</span><h1>'+view+'</h1><p>Раздел сообщества.</p></div>';
}
async function loadPoll(pollId) {
  const detail=$("#pollDetail"), box=$("#pollInteractive"); if(!detail||!box)return;
  detail.hidden=false; box.innerHTML='<p class="muted-small">Загружаем опрос...</p>';
  try {
    const result=await api("/polls/"+pollId+"/results"), options=result.options||[];
    box.innerHTML='<button class="back-button" id="closePollDetail">← К списку</button><h2>'+escapeHtml(result.title||"Опрос")+'</h2><p>'+escapeHtml(result.question||"")+'</p><div class="poll-options-list">'+options.map(o=>'<label class="poll-option"><input type="'+(result.allow_multiple?"checkbox":"radio")+'" name="pollOption" value="'+(o.option_id??o.id)+'"><span>'+escapeHtml(o.option_text)+'</span><small>'+Number(o.votes_count||0)+' · '+Number(o.percentage||0)+'%</small><i style="width:'+Math.max(0,Math.min(100,Number(o.percentage)||0))+'%"></i></label>').join("")+'</div><button class="form-submit" id="submitPollVote" data-poll-id="'+pollId+'">Проголосовать</button><p class="muted-small">Участников: '+Number(result.total_voters||0)+'</p>';
    detail.scrollIntoView({behavior:"smooth",block:"start"});
  } catch(error){box.textContent=error.message;}
}
async function loadPollCatalog() {
  const box=$("#pollCatalog"); if(!box)return;
  try {const data=await api("/polls"), polls=Array.isArray(data)?data:(data.items||data.polls||[]);
    box.innerHTML=polls.length?polls.map(p=>'<article class="catalog-item"><div><span class="catalog-meta">ОПРОС · '+escapeHtml(p.author||"Участник")+'</span><h3>'+escapeHtml(p.title||"Без названия")+'</h3><p>'+escapeHtml(p.question||"")+'</p><small>'+Number(p.voters_count||0)+' участников</small></div><button class="secondary-button" data-open-poll="'+p.id+'">Открыть</button></article>').join(""):'<div class="empty-state"><strong>Пока нет опросов</strong>Создай первый опрос сообщества.</div>';
  } catch(error){box.textContent="Не удалось загрузить опросы: "+error.message;}
}
async function loadQuizCatalog() {
  const box=$("#quizCatalog"); if(!box)return;
  try {const data=await api("/quizzes"), quizzes=Array.isArray(data)?data:(data.items||data.quizzes||[]);
    box.innerHTML=quizzes.length?quizzes.map(q=>'<article class="catalog-item"><div><span class="catalog-meta">ВИКТОРИНА · '+escapeHtml(q.author||"Участник")+'</span><h3>'+escapeHtml(q.title||"Без названия")+'</h3><p>'+escapeHtml(q.description||"")+'</p><small>'+Number(q.questions_count||0)+' вопросов · '+Number(q.attempts_count||0)+' прохождений</small></div><button class="secondary-button" data-open-quiz="'+q.id+'">Пройти</button></article>').join(""):'<div class="empty-state"><strong>Пока нет викторин</strong>Создай первую викторину.</div>';
  } catch(error){box.textContent="Не удалось загрузить викторины: "+error.message;}
}
async function startQuiz(id) {
  if(!requireAuth())return; const box=$("#quizPlay"); if(!box)return;
  box.hidden=false; box.innerHTML='<p>Загружаем викторину...</p>';
  try {const quiz=await api("/quizzes/"+id), attempt=await api("/quizzes/"+id+"/start",{method:"POST"});
    box.innerHTML='<h2>'+escapeHtml(quiz.title||"Викторина")+'</h2><p>'+escapeHtml(quiz.description||"")+'</p>'+(quiz.questions||[]).map((q,i)=>'<div class="quiz-question" data-question-id="'+q.id+'"><strong>'+(i+1)+'. '+escapeHtml(q.question_text)+'</strong>'+q.options.map(o=>'<label class="quiz-option"><input type="radio" name="q'+q.id+'" value="'+(o.id??o.option_id)+'"> '+escapeHtml(o.option_text||o.text||"Вариант")+'</label>').join("")+'</div>').join("")+'<button class="form-submit" id="finishQuiz" data-attempt-id="'+(attempt.id||attempt.attempt_id)+'">Завершить</button><p id="quizResult" class="form-message"></p>';
    box.scrollIntoView({behavior:"smooth",block:"start"});
  } catch(error){box.textContent=error.message;}
}
async function loadShopItems(selector){
  const box=$(selector);if(!box)return;
  try{const data=await api("/shop/items");const items=data.items||[];box.innerHTML=items.length?items.map(item=>'<article class="shop-item">'+(item.image_url?'<img src="'+escapeHtml(item.image_url)+'" alt="">':'<div class="shop-placeholder">✦</div>')+'<div><strong>'+escapeHtml(item.name)+'</strong><p>'+escapeHtml(item.description||"")+'</p><b>◆ '+item.price+' ПМ</b></div><button data-buy-item="'+item.id+'">Купить</button></article>').join(""):'<p class="muted-small">Товаров пока нет.</p>';}catch(error){box.textContent=error.message;}
}
async function loadInventory(){
  const box=$("#shopContent");if(!box)return;
  try{const data=await api("/shop/inventory");box.innerHTML=(data.items||[]).map(item=>'<article class="shop-item"><div class="shop-placeholder">✓</div><div><strong>'+escapeHtml(item.name)+'</strong><p>В инвентаре</p></div></article>').join("")||'<p>Инвентарь пуст.</p>';}catch(error){box.textContent=error.message;}
}
async function buyItem(id){
  if(!requireAuth())return;
  try{const result=await api("/shop/items/"+id+"/purchase",{method:"POST"});showToast(result.message||"Покупка успешна");await loadPm();}catch(error){showToast(error.message);}
}
async function openPost(postId){
  try{
    const post=await api("/posts/"+postId);$("#feedContent").hidden=true;$("#featurePanel").hidden=false;
    $("#featurePanel").innerHTML='<button class="back-button" id="backToFeed">← Назад к ленте</button><article class="single-post">'+(post.image_url?'<img class="single-post-image" src="'+escapeHtml(post.image_url)+'" alt="">':'')+'<div class="single-post-body"><div class="post-topline">u/'+escapeHtml(post.author||post.username||"Участник")+' · '+formatDate(post.created_at)+'</div><h1>'+escapeHtml(post.title)+'</h1><p>'+escapeHtml(post.body||"")+'</p><div class="single-post-comments"><h2>Обсуждение</h2><div id="singleComments"></div><form id="singleCommentForm"><input name="body" required placeholder="Написать комментарий..."><button>Отправить</button></form></div></div></article>';
    const box={querySelector:()=>$("#singleComments")};await loadComments(postId,box);$("#backToFeed").onclick=()=>setView("feed");
    $("#singleCommentForm").onsubmit=async e=>{e.preventDefault();if(!requireAuth())return;try{await api("/posts/"+postId+"/comments",{method:"POST",body:JSON.stringify({body:e.target.elements.body.value})});e.target.reset();await loadComments(postId,box);}catch(err){showToast(err.message);}};
  }catch(error){showToast(error.message);}
}

postFeed.addEventListener("click", async event => {
  const card = event.target.closest(".post-card");
  if (!card) return;
  const postId = card.dataset.postId;
  if (event.target.closest("[data-reaction]")) {
    if (!requireAuth()) return;
    const reaction = Number(event.target.closest("[data-reaction]").dataset.reaction);
    try { await api(`/posts/${postId}/reaction`, { method:"PUT", body:JSON.stringify({reaction}) }); await loadPosts(); }
    catch (error) { showToast(error.message); }
  }
  if (event.target.closest("[data-comments]")) {
    const box = card.querySelector(".comments-box");
    box.classList.toggle("open");
    if (box.classList.contains("open")) loadComments(postId, box);
  }
  if (event.target.closest("[data-spoiler]")) {
    const spoiler = card.querySelector("[data-spoiler]");
    spoiler.hidden = true; card.querySelector(".post-body").hidden = false;
  }
  if (event.target.closest("[data-share]")) {
    try { await navigator.clipboard.writeText(`${location.origin}/#post-${postId}`); showToast("Ссылка скопирована"); }
    catch { showToast("Не удалось скопировать ссылку"); }
  }
  if (event.target.closest("[data-save]")) showToast("Сохранение публикаций пока не поддерживается API.");
});
postFeed.addEventListener("submit", async event => {
  if (!event.target.matches(".comment-form")) return;
  event.preventDefault();
  if (!requireAuth()) return;
  const card = event.target.closest(".post-card");
  const input = event.target.elements.body;
  try {
    await api(`/posts/${card.dataset.postId}/comments`, { method:"POST", body:JSON.stringify({body:input.value}) });
    input.value = ""; await loadComments(card.dataset.postId, card.querySelector(".comments-box"));
    showToast("Комментарий добавлен");
  } catch (error) { showToast(error.message); }
});

$("#authForm").addEventListener("submit", submitAuth);
$("#postForm").addEventListener("submit", async event => {
  event.preventDefault();
  if (!requireAuth()) return;
  const data = new FormData(event.currentTarget);
  const payload = {
    topic_id:Number(data.get("topic_id")), title:data.get("title"), body:data.get("body"),
    image_url:data.get("image_url") || null, video_url:data.get("video_url") || null,
    is_spoiler:data.get("is_spoiler") === "on"
  };
  try {
    await api("/posts", {method:"POST",body:JSON.stringify(payload)});
    closeModal("postModal"); event.currentTarget.reset(); showToast("Публикация создана!");
    await loadPosts();
  } catch (error) { $("#postMessage").textContent = error.message; }
});
document.querySelectorAll("[data-close]").forEach(button => button.addEventListener("click", () => closeModal(button.dataset.close)));
document.querySelectorAll(".modal-backdrop").forEach(backdrop => backdrop.addEventListener("click", event => { if (event.target === backdrop) backdrop.hidden = true; }));
document.querySelectorAll("[data-auth-mode]").forEach(button => button.addEventListener("click", () => setAuthMode(button.dataset.authMode)));
$("#openAuth").addEventListener("click", () => state.accessToken ? logout() : openModal("authModal"));
$("#topAuth").addEventListener("click", () => state.accessToken ? logout() : openModal("authModal"));
$("#openPostModal").addEventListener("click", async () => { if (!requireAuth()) return; await loadTopics(); openModal("postModal"); });
document.addEventListener("click", event => {
  if (event.target.closest("#clickSharon")) clickSharon();
  const buy=event.target.closest("[data-buy-item]"); if(buy) buyItem(Number(buy.dataset.buyItem));
  if(event.target.closest("[data-shop-tab=inventory]")) loadInventory();
  if(event.target.closest("[data-shop-tab=catalog]")) loadShopItems("#shopContent");
  const open=event.target.closest("[data-open-post]"); if(open) openPost(Number(open.dataset.openPost));
  const season=event.target.closest("[data-season-tile]");
  if(season){const name=season.dataset.seasonTile;const map={"Теории и лор":"теория","Фан-арт":"арт","Обсуждения":"обсуждение","Викторины":"викторина","Видео":"видео","Фан-творчество":"творч"};setView("feed");if(map[name]){state.search=map[name];$("#searchInput").value=state.search;loadPosts();}else{setSeason(name);}}
});
$("#loadMore").addEventListener("click", () => { state.offset += state.limit; loadPosts(true); });
$("#refreshFeed").addEventListener("click", event => { event.preventDefault(); loadPosts(); });
$("#themeToggle").addEventListener("click", () => { document.body.classList.toggle("light"); localStorage.setItem("ig_theme", document.body.classList.contains("light") ? "light" : "dark"); });
document.querySelectorAll("[data-season]").forEach(button => button.addEventListener("click", () => setSeason(button.dataset.season)));

$("#manageCommunities").addEventListener("click", () => {
  const panel = $("#hiddenCommunities");
  const isOpening = panel.hidden;
  panel.hidden = !isOpening;
  $("#manageCommunities").setAttribute("aria-expanded", String(isOpening));
});
document.querySelectorAll("[data-hide-community]").forEach(button => {
  button.addEventListener("click", event => {
    event.stopPropagation();
    hideCommunity(button.dataset.hideCommunity);
  });
});
document.querySelectorAll("[data-view]").forEach(button => button.addEventListener("click", () => setView(button.dataset.view)));
document.querySelectorAll("[data-sort]").forEach(button => button.addEventListener("click", () => {
  state.sort = button.dataset.sort;
  document.querySelectorAll("[data-sort]").forEach(el => el.classList.toggle("active", el === button));
  loadPosts();
}));
let searchTimer;
$("#searchInput").addEventListener("input", event => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => { state.search = event.target.value; loadPosts(); }, 350);
});

document.addEventListener("submit", async event => {
  const form=event.target;
  if(form.id==="pollCreateForm"){
    event.preventDefault(); if(!requireAuth())return;
    const d=new FormData(form), options=String(d.get("options")).split("\n").map(x=>x.trim()).filter(Boolean);
    if(options.length<2||options.length>10){$("#pollMessage").textContent="Укажи от 2 до 10 вариантов.";return;}
    const expires=d.get("expires_at");
    try{await api("/polls",{method:"POST",body:JSON.stringify({title:d.get("title"),question:d.get("question"),options,allow_multiple:d.has("multiple"),allow_change:d.has("change"),expires_at:expires?new Date(expires).toISOString():null})});showToast("Опрос создан");form.reset();form.hidden=true;await loadPollCatalog();}
    catch(error){$("#pollMessage").textContent=error.message;}
  }
  if(form.id==="quizCreateForm"){
    event.preventDefault(); if(!requireAuth())return; const d=new FormData(form);
    try{const result=await api("/quizzes",{method:"POST",body:JSON.stringify({title:d.get("title"),description:d.get("description")||null})});const id=result.id||result.quiz_id||result.quiz?.id;if(!id)throw new Error("Сервер не вернул ID викторины");$("#quizQuestionForm").elements.quiz_id.value=id;$("#quizQuestionForm").hidden=false;$("#quizCreated").textContent="Викторина создана. Добавь вопросы ниже.";form.hidden=true;await loadQuizCatalog();}
    catch(error){$("#quizCreated").textContent=error.message;}
  }
  if(form.id==="quizQuestionForm"){
    event.preventDefault(); if(!requireAuth())return; const d=new FormData(form), options=String(d.get("options")).split("\n").map(x=>x.trim()).filter(Boolean), correct=Number(d.get("correct_option"));
    if(options.length<2||correct<1||correct>options.length){$("#quizQuestionMessage").textContent="Нужно минимум 2 варианта; номер правильного ответа должен им соответствовать.";return;}
    try{await api("/quizzes/"+Number(d.get("quiz_id"))+"/questions",{method:"POST",body:JSON.stringify({question_text:d.get("question_text"),options,correct_option:correct-1})});form.reset();form.elements.quiz_id.value=d.get("quiz_id");$("#quizQuestionMessage").textContent="Вопрос добавлен. Можешь добавить следующий.";}
    catch(error){$("#quizQuestionMessage").textContent=error.message;}
  }
});
document.addEventListener("click",async event=>{
  if(event.target.closest("#closeFeatureWindow")){setView("feed");return;}
  if(event.target.closest("#openPollCreate")){if(!requireAuth())return;$("#pollCreateForm").hidden=!$("#pollCreateForm").hidden;}
  if(event.target.closest("#refreshPolls"))loadPollCatalog();
  if(event.target.closest("#refreshQuizzes"))loadQuizCatalog();
  if(event.target.closest("#closePollDetail"))$("#pollDetail").hidden=true;
  const pollOpen=event.target.closest("[data-open-poll]");if(pollOpen)await loadPoll(Number(pollOpen.dataset.openPoll));
  if(event.target.closest("#openQuizCreate")){if(!requireAuth())return;$("#quizCreateForm").hidden=!$("#quizCreateForm").hidden;}
  const quizOpen=event.target.closest("[data-open-quiz]");if(quizOpen)await startQuiz(Number(quizOpen.dataset.openQuiz));
  if(event.target.id==="submitPollVote"){if(!requireAuth())return;const chosen=[...$("#pollInteractive").querySelectorAll('input[name="pollOption"]:checked')].map(x=>Number(x.value));if(!chosen.length){showToast("Выбери вариант ответа");return;}try{await api("/polls/"+Number(event.target.dataset.pollId)+"/vote",{method:"POST",body:JSON.stringify({option_ids:chosen})});showToast("Голос принят");await loadPoll(Number(event.target.dataset.pollId));}catch(error){showToast(error.message);}}
  if(event.target.id==="finishQuiz"){const id=Number(event.target.dataset.attemptId);try{for(const q of $("#quizPlay").querySelectorAll(".quiz-question")){const answer=q.querySelector("input:checked");if(!answer)throw new Error("Ответь на каждый вопрос");await api("/quiz-attempts/"+id+"/answer",{method:"POST",body:JSON.stringify({question_id:Number(q.dataset.questionId),option_id:Number(answer.value)})});}const result=await api("/quiz-attempts/"+id+"/finish",{method:"POST"});$("#quizPlay").insertAdjacentHTML("beforeend",'<pre class="api-result">'+escapeHtml(JSON.stringify(result,null,2))+'</pre>');}catch(error){showToast(error.message);}}
});

document.querySelector(".view-toggle")?.addEventListener("click", event => { state.density=state.density==="compact"?"comfortable":"compact"; localStorage.setItem("ig_density",state.density); event.currentTarget.textContent=state.density==="compact"?"▦ Много":"▤ Крупно"; event.currentTarget.title=state.density==="compact"?"Показать крупные публикации":"Показать больше публикаций"; loadPosts(); showToast(state.density==="compact"?"Компактная лента":"Крупные публикации"); });
document.querySelector(".view-toggle").textContent=state.density==="compact"?"▦ Много":"▤ Крупно";
if (localStorage.getItem("ig_theme") === "light") document.body.classList.add("light");
setUser(state.username);
renderCommunitySettings();
loadTopics();
const allowedViews = ["feed","discover","popular","questions","theories","creative","clicker","shop","polls","quizzes","seasons","rules","help","feedback"];
const hashView = location.hash.slice(1);
const savedView = allowedViews.includes(hashView) ? hashView : (localStorage.getItem("ig_current_view") || "feed");
if (["clicker","shop","polls","quizzes","seasons","rules","help","feedback"].includes(savedView)) setView(savedView);
else setView("feed");
const savedScroll = JSON.parse(sessionStorage.getItem("ig_scroll_state") || "{}");
const featurePanelForScroll = $("#featurePanel");
if (featurePanelForScroll) featurePanelForScroll.addEventListener("scroll", () => {
  if (!featurePanelForScroll.hidden) sessionStorage.setItem("ig_scroll_state", JSON.stringify({view:state.currentView,panelY:featurePanelForScroll.scrollTop}));
}, {passive:true});
window.addEventListener("scroll", () => sessionStorage.setItem("ig_scroll_state", JSON.stringify({view:state.currentView,windowY:window.scrollY})), {passive:true});
window.addEventListener("pagehide", () => {
  const panel=$("#featurePanel");
  sessionStorage.setItem("ig_scroll_state", JSON.stringify({windowY:window.scrollY,panelY:panel&&!panel.hidden?panel.scrollTop:0}));
});
window.addEventListener("pageshow", () => requestAnimationFrame(() => setTimeout(() => {
  if (["clicker","shop","polls","quizzes","seasons","rules","help","feedback"].includes(savedView)) {
    const panel=$("#featurePanel"); if(panel && savedScroll.view === savedView) panel.scrollTop=savedScroll.panelY||0;
  } else if(savedScroll.view === savedView) window.scrollTo(0,savedScroll.windowY||0);
},300)), {once:true});
loadPosts();
loadPm();
