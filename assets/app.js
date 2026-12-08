{
const T = {
  ar: {nav_cases:"الحالات",nav_articles:"الشروح",nav_tools:"الأدوات",nav_about:"نبذة",nav_contact:"تواصل",
    cta_cases:"تصفّح الحالات",cta_articles:"اقرأ الشروح",cases_h:"الحالات السريرية",articles_h:"شروح علمية",
    tools_h:"أدوات ومراجع",about_h:"نبذة",contact_h:"تواصل",search:"ابحث في الحالات…",all:"الكل",
    privacy_note:"جميع الحالات منشورة بموافقة المرضى وبعد إخفاء ما يدل على هويتهم.",
    disclaimer:"المحتوى للتثقيف ولا يغني عن الكشف عند طبيب.",
    s_cases:"حالة",s_articles:"شرح",s_tools:"أداة",none:"لا توجد نتائج مطابقة.",
    empty_cases:"لم تُضف حالات بعد.",empty_articles:"لم تُضف شروح بعد.",empty_tools:"لم تُضف أدوات بعد.",
    sample:"مثال تجريبي",open:"فتح",email:"البريد",phone:"الجوال",whatsapp:"واتساب",instagram:"إنستغرام",x:"إكس",linkedin:"لينكدإن",location:"الموقع",
    loadErr:"تعذّر تحميل المحتوى."},
  en: {nav_cases:"Cases",nav_articles:"Articles",nav_tools:"Tools",nav_about:"About",nav_contact:"Contact",
    cta_cases:"Browse cases",cta_articles:"Read articles",cases_h:"Clinical cases",articles_h:"Explanations",
    tools_h:"Tools & references",about_h:"About",contact_h:"Contact",search:"Search cases…",all:"All",
    privacy_note:"All cases are shared with patient consent and with identifying details removed.",
    disclaimer:"Educational content; not a substitute for an in-person examination.",
    s_cases:"Cases",s_articles:"Articles",s_tools:"Tools",none:"No matching results.",
    empty_cases:"No cases yet.",empty_articles:"No articles yet.",empty_tools:"No tools yet.",
    sample:"Sample",open:"Open",email:"Email",phone:"Phone",whatsapp:"WhatsApp",instagram:"Instagram",x:"X",linkedin:"LinkedIn",location:"Location",
    loadErr:"Could not load content."}
};
let lang = "ar";
try { const sv = localStorage.getItem("lang"); if (sv === "ar" || sv === "en") lang = sv; } catch(e) {}
const D = {site:{}, cases:[], articles:[], tools:[], labels:{}};
let cat = "all", query = "";

const $ = s => document.querySelector(s);
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const L = (o, k) => (o && (o[k+"_"+lang] || o[k+"_"+(lang==="ar"?"en":"ar")])) || "";
const safeUrl = u => { u = String(u||"").trim(); return /^(https:\/\/|images\/|\/images\/|content\/|files\/|\/files\/)/i.test(u) ? u.replace(/^\//, "") : ""; };
const md = s => { const h = window.marked ? marked.parse(String(s||"")) : esc(s).replace(/\n/g,"<br>"); return window.DOMPurify ? DOMPurify.sanitize(h) : esc(s); };
const fmtDate = d => { if(!d) return ""; const [y,m,dd] = String(d).slice(0,10).split("-").map(Number); if(!y) return ""; try { return new Date(y,(m||1)-1,dd||1).toLocaleDateString(lang==="ar"?"ar-SA-u-ca-gregory-nu-latn":"en-GB",{year:"numeric",month:"short",day:"numeric"}); } catch(e){ return d; } };
const toothIcon = '<svg viewBox="0 0 40 40" aria-hidden="true"><path d="M20 6c-4-3-11-2-13 4-2 5 1 9 2 14 1 6 2 11 5 11 3 0 3-8 6-8s3 8 6 8 4-5 5-11c1-5 4-9 2-14-2-6-9-7-13-4z" fill="none" stroke="currentColor" stroke-width="2"/></svg>';
const sampleTag = o => o.sample ? `<span class="sample">${esc(T[lang].sample)}</span>` : "";

async function load(name){
  try { const r = await fetch("content/"+name+".json", {cache:"no-cache"}); if(!r.ok) throw 0; return await r.json(); }
  catch(e){ return null; }
}

function applyStatic(){
  const t = T[lang];
  document.documentElement.lang = lang; document.documentElement.dir = lang==="ar"?"rtl":"ltr";
  document.querySelectorAll("[data-t]").forEach(el => { if(t[el.dataset.t]) el.textContent = t[el.dataset.t]; });
  document.querySelectorAll("[data-tp]").forEach(el => el.placeholder = t[el.dataset.tp]);
  $("#langBtn").textContent = lang==="ar" ? "EN" : "عربي";
  const s = D.site;
  document.querySelectorAll('[data-f="name"]').forEach(el => el.textContent = L(s,"name") || el.textContent);
  document.querySelectorAll('[data-f="title"]').forEach(el => el.textContent = L(s,"title"));
  document.querySelectorAll('[data-f="tagline"]').forEach(el => el.textContent = L(s,"tagline"));
  document.querySelectorAll('[data-f="bio"]').forEach(el => el.innerHTML = md(L(s,"bio")));
  if (L(s,"name")) document.title = L(s,"name");
  const bl = L(D.labels,"brand_line");
  if (bl) $("#brandLine").innerHTML = bl.split("|").map(x => `<span>${esc(x.trim())}</span>`).filter(x => x !== "<span></span>").join("<i>|</i>");
  const ph = safeUrl(s.photo);
  $("#portrait").innerHTML = ph ? `<img src="${esc(ph)}" alt="${esc(L(s,"name"))}">` : `<img class="logo" src="assets/brand/mark-stone.png" alt="">`;
  $("#stats").innerHTML = [["cases",D.cases.length],["articles",D.articles.length],["tools",D.tools.length]]
    .map(([k,v]) => `<div><dt>${esc(t["s_"+k])}</dt><dd>${v}</dd></div>`).join("");
  const c = [["email",s.email,"mailto:"],["phone",s.phone,"tel:"],["whatsapp",s.whatsapp,"https://wa.me/"],["instagram",s.instagram,"https://instagram.com/"],["x",s.x,"https://x.com/"],["linkedin",s.linkedin,""],["location",L(s,"location"),null]]
    .filter(r => r[1]);
  $("#contactList").innerHTML = c.map(([k,v,p]) => {
    const clean = String(v).trim().replace(/^@/,"");
    let href = p===null ? "" : p==="" ? safeUrl(v)
      : k==="whatsapp" ? p + clean.replace(/\D/g,"")
      : k==="phone" ? p + clean.replace(/[^\d+]/g,"")
      : p + clean.replace(/[^\w.@+\-]/g,"");
    const inner = `<b>${esc(t[k])}</b><span dir="ltr" style="border:0;padding:0;min-height:0;background:none">${esc(v)}</span>`;
    return `<li>${href ? `<a href="${esc(href)}" target="_blank" rel="noopener">${inner}</a>` : `<span>${inner}</span>`}</li>`;
  }).join("");
  const hasC = c.length > 0;
  $("#contact").hidden = !hasC;
  const cl = document.querySelector('.nav a[href="#contact"]'); if (cl) cl.hidden = !hasC;
  $("#yr").textContent = new Date().getFullYear();
}

function renderChips(){
  const cats = [...new Set(D.cases.map(c => L(c,"category")).filter(Boolean))];
  $("#chips").innerHTML = [["all",T[lang].all],...cats.map(c=>[c,c])]
    .map(([v,l]) => `<button class="chip" type="button" data-c="${esc(v)}" aria-pressed="${cat===v}">${esc(l)}</button>`).join("");
}

function renderCases(){
  const t = T[lang], q = query.trim().toLowerCase();
  const items = D.cases.map((c,i)=>[c,i]).filter(([c]) => (cat==="all" || L(c,"category")===cat) &&
    (!q || [L(c,"title"),L(c,"summary"),L(c,"category"),L(c,"body")].join(" ").toLowerCase().includes(q)));
  $("#caseGrid").innerHTML = !D.cases.length ? `<div class="empty">${esc(t.empty_cases)}</div>` :
    !items.length ? `<div class="empty">${esc(t.none)}</div>` :
    items.map(([c,i]) => {
      const img = safeUrl((c.images && c.images[0] && (c.images[0].image||c.images[0])) || c.cover);
      return `<button class="card" type="button" data-open="cases:${i}">
        <div class="thumb">${img ? `<img loading="lazy" src="${esc(img)}" alt="">` : toothIcon}</div>
        <div class="card-b"><div class="meta">${L(c,"category")?`<span class="tag">${esc(L(c,"category"))}</span>`:""}${sampleTag(c)}</div>
        <h3>${esc(L(c,"title"))}</h3><p>${esc(L(c,"summary"))}</p></div></button>`; }).join("");
}

function renderArticles(){
  const t = T[lang];
  $("#articleList").innerHTML = !D.articles.length ? `<div class="empty">${esc(t.empty_articles)}</div>` :
    D.articles.map((a,i) => `<button class="row" type="button" data-open="articles:${i}">
      <h3>${esc(L(a,"title"))}${sampleTag(a)}</h3><span class="date">${esc(fmtDate(a.date))}</span>
      <p>${esc(L(a,"summary"))}</p></button>`).join("");
}

function renderTools(){
  const t = T[lang];
  $("#toolGrid").innerHTML = !D.tools.length ? `<div class="empty">${esc(t.empty_tools)}</div>` :
    D.tools.map(o => { const href = safeUrl(o.file) || safeUrl(o.link);
      const name = L(o,"name"); const ic = esc((name||"•").trim().charAt(0));
      const inner = `<span class="ic">${ic}</span><span><h3 style="margin:0">${esc(name)}${sampleTag(o)}</h3><p>${esc(L(o,"description"))}</p></span>`;
      return href ? `<a class="tool" href="${esc(href)}" target="_blank" rel="noopener">${inner}</a>` : `<div class="tool">${inner}</div>`; }).join("");
}

function openItem(kind, i){
  const o = D[kind][i]; if(!o) return;
  const imgs = (o.images||[]).map(x => typeof x==="string" ? {image:x} : x).filter(x => safeUrl(x.image));
  $("#dlgBody").innerHTML = `<div class="meta">${L(o,"category")?`<span class="tag">${esc(L(o,"category"))}</span>`:""}
      ${o.date?`<span class="date">${esc(fmtDate(o.date))}</span>`:""}${sampleTag(o)}</div>
    <h2>${esc(L(o,"title"))}</h2>
    ${imgs.length?`<div class="gallery">${imgs.map(x=>`<figure><img src="${esc(safeUrl(x.image))}" alt="${esc(L(x,"caption"))}">${L(x,"caption")?`<figcaption>${esc(L(x,"caption"))}</figcaption>`:""}</figure>`).join("")}</div>`:""}
    <div class="prose">${md(L(o,"body") || L(o,"summary"))}</div>`;
  const d = $("#dlg"); d.dir = document.documentElement.dir;
  if (d.showModal) d.showModal(); else d.setAttribute("open","");
}

function renderAll(){ applyStatic(); renderChips(); renderCases(); renderArticles(); renderTools(); }

document.addEventListener("click", e => {
  const ch = e.target.closest(".chip"); if(ch){ cat = ch.dataset.c; renderChips(); renderCases(); return; }
  const op = e.target.closest("[data-open]"); if(op){ const [k,i] = op.dataset.open.split(":"); openItem(k, +i); return; }
});
$("#q").addEventListener("input", e => { query = e.target.value; renderCases(); });
$("#langBtn").addEventListener("click", () => { lang = lang==="ar"?"en":"ar"; cat="all"; try{localStorage.setItem("lang",lang);}catch(e){} renderAll(); });
$("#dlgClose").addEventListener("click", () => $("#dlg").close ? $("#dlg").close() : $("#dlg").removeAttribute("open"));
$("#dlg").addEventListener("click", e => { if(e.target.id==="dlg") e.target.close(); });

renderAll();
Promise.all(["site","cases","articles","tools","labels"].map(load)).then(([s,c,a,t,lb]) => {
  D.labels = lb || {};
  for (const lg of ["ar","en"]) for (const k in T[lg]) { const v = D.labels[k+"_"+lg]; if (typeof v === "string" && v.trim()) T[lg][k] = v.trim(); }
  if(!s && !c) { $("#caseGrid").innerHTML = `<div class="empty">${esc(T[lang].loadErr)}</div>`; }
  D.site = s || {};
  const only = D.site.languages;
  if (only === "ar" || only === "en") { lang = only; $("#langBtn").hidden = true; } D.cases = (c && c.items) || []; D.articles = ((a && a.items) || []).slice().sort((x,y)=>String(y.date||"").localeCompare(String(x.date||""))); D.tools = (t && t.items) || [];
  renderAll();
});
}
