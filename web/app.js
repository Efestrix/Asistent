// Logika stránky: posílá zprávy serveru a zobrazuje odpovědi.

const vyberModelu = document.getElementById("model");
const konverzace = document.getElementById("konverzace");
const formular = document.getElementById("formular");
const vstup = document.getElementById("vstup");
const tlacitkoOdeslat = document.getElementById("odeslat");

const seznamKonverzaci = document.getElementById("seznam");

let historie = []; // celá konverzace, posíláme ji serveru pokaždé celou
let aktualniId = crypto.randomUUID(); // náhodné id = název souboru na disku

// Načte seznam stažených modelů z Ollamy do výběru.
async function nactiModely() {
  try {
    const odpoved = await fetch("/api/modely");
    if (!odpoved.ok) throw new Error((await odpoved.json()).detail);
    for (const nazev of await odpoved.json()) {
      const moznost = document.createElement("option");
      moznost.value = nazev;
      moznost.textContent = nazev;
      vyberModelu.appendChild(moznost);
    }
  } catch (chyba) {
    pridejZpravu("chyba", "Chyba", chyba.message);
  }
}

// Zabrání tomu, aby se text z modelu vykreslil jako HTML.
function bezpecnyText(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

// Bloky ```kód``` zobrazí jako tmavý rámeček, ve zbytku textu převede vzorce (matematika.js).
function naformatuj(text) {
  // split s (...) v regulárním výrazu vrátí střídavě: text, kód, text, kód, …
  // \n* kolem bloku: prázdné řádky před a za rámečkem zahodíme, jinak by tam byla velká mezera
  const casti = text.split(/\n*```[\w+#-]*\n?([\s\S]*?)```\n*/);
  return casti
    .map((cast, i) => {
      const bezpecne = bezpecnyText(cast);
      return i % 2 === 1 ? `<pre><code>${bezpecne}</code></pre>` : zakladniMarkdown(prevedVzorce(bezpecne));
    })
    .join("");
}

// Modely formátují text „Markdownem“: **tučně**, ## nadpis, * odrážka, `kód`.
// Převedeme to nejčastější na HTML, ať tam nejsou vidět hvězdičky.
function zakladniMarkdown(html) {
  return html
    .replace(/^#{1,6}\s+(.+)$/gm, '<strong class="nadpis">$1</strong>') // ## Nadpis
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")                    // **tučně**
    .replace(/^(\s*)[*-]\s+/gm, "$1• ")                                   // * odrážka
    .replace(/(^|[^*\w])\*(?!\s)([^*\n]+?)\*(?!\w)/g, "$1<em>$2</em>")   // *kurzíva*
    .replace(/`([^`\n]+)`/g, "<code>$1</code>");                          // `kód`
}

// Seznam zdrojů z hledání na webu jako klikací odkazy.
function zdrojeHtml(zdroje) {
  if (!zdroje || zdroje.length === 0) return "";
  const polozky = zdroje
    .map((z, i) => `<li>[${i + 1}] <a href="${bezpecnyText(z.odkaz)}" target="_blank" rel="noopener">` +
                   `${bezpecnyText(z.nazev || z.odkaz)}</a></li>`)
    .join("");
  return `<div class="zdroje"><span class="kdo">Zdroje</span><ol>${polozky}</ol></div>`;
}

function pridejZpravu(trida, kdo, text, zdroje) {
  konverzace.querySelector(".uvod")?.remove();
  const prvek = document.createElement("div");
  prvek.className = "zprava " + trida;
  prvek.innerHTML = `<span class="kdo">${bezpecnyText(kdo)}</span>` + naformatuj(text) + zdrojeHtml(zdroje);
  konverzace.appendChild(prvek);
  konverzace.scrollTop = konverzace.scrollHeight;
  return prvek;
}

async function odesli() {
  const text = vstup.value.trim();
  if (!text) return;

  vstup.value = "";
  historie.push({ role: "user", content: text });
  pridejZpravu("ja", "Ty", text);
  const jeRada = prepinacRady.checked;
  const jeWeb = prepinacWebu.checked;
  const cekani = pridejZpravu("", "…", (jeWeb ? "Hledám na webu… " : "") + (jeRada
    ? "Rada zasedá… Modely odpovídají jeden po druhém, může to trvat i pár minut."
    : "Přemýšlím…"));
  tlacitkoOdeslat.disabled = true;

  try {
    const odpoved = await fetch(jeRada ? "/api/rada" : "/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model: vyberModelu.value, zpravy: historie, web: jeWeb }),
    });
    const data = await odpoved.json();
    cekani.remove();
    if (!odpoved.ok) throw new Error(data.detail);

    if (jeRada) {
      zobrazRadu(data);
      // do historie ukládáme jen výsledné shrnutí (když se nepovedlo, první odpověď)
      const vysledek = data.shrnuti ?? Object.values(data.odpovedi)[0];
      historie.push({ role: "assistant", content: vysledek, model: "Rada", zdroje: data.zdroje });
    } else {
      historie.push({ role: "assistant", content: data.odpoved, model: data.model, zdroje: data.zdroje });
      pridejZpravu("", data.model, data.odpoved, data.zdroje);
    }
  } catch (chyba) {
    cekani.remove();
    historie.pop(); // zprávu bez odpovědi zapomeneme
    pridejZpravu("chyba", "Chyba", chyba.message);
    return;
  } finally {
    tlacitkoOdeslat.disabled = false;
    vstup.focus();
  }
  await ulozKonverzaci(); // sem se dostaneme jen když odpověď přišla
}

// ---------- Rada ----------

const prepinacRady = document.getElementById("rada");
const prepinacWebu = document.getElementById("web");

// Když je zapnutá Rada, výběr modelu nedává smysl (odpovídají všechny).
prepinacRady.addEventListener("change", () => {
  vyberModelu.disabled = prepinacRady.checked;
});

// Vykreslí výsledek Rady: odpovědi jednotlivých modelů (rozbalovací) a pod nimi shrnutí.
function zobrazRadu(data) {
  const prvek = pridejZpravu("rada", "Rada", "");
  let html = "";
  for (const [model, text] of Object.entries(data.odpovedi)) {
    // <details> je rozbalovací blok: <summary> je jeho nadpis, na který se kliká
    html += `<details><summary>${bezpecnyText(model)}</summary>${naformatuj(text)}</details>`;
  }
  for (const [kdo, text] of Object.entries(data.chyby)) {
    html += `<p class="chyba-rady">${bezpecnyText(kdo)}: ${bezpecnyText(text)}</p>`;
  }
  if (data.shrnuti) {
    html += `<div class="shrnuti"><span class="kdo">Shrnutí</span>${naformatuj(data.shrnuti)}</div>`;
  }
  html += zdrojeHtml(data.zdroje);
  prvek.insertAdjacentHTML("beforeend", html);
  konverzace.scrollTop = konverzace.scrollHeight;
}

formular.addEventListener("submit", (udalost) => {
  udalost.preventDefault(); // jinak by se stránka znovu načetla
  odesli();
});

// Enter odešle, Shift+Enter udělá nový řádek.
vstup.addEventListener("keydown", (udalost) => {
  if (udalost.key === "Enter" && !udalost.shiftKey) {
    udalost.preventDefault();
    odesli();
  }
});

// ---------- Historie konverzací ----------

// Uloží aktuální konverzaci na disk (přes server) a obnoví seznam vlevo.
async function ulozKonverzaci() {
  // Ukládá se i jméno modelu u každé odpovědi, aby bylo vidět i po znovuotevření
  await fetch(`/api/konverzace/${aktualniId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ zpravy: historie }),
  });
  await nactiSeznam();
}

// Načte seznam uložených konverzací do panelu vlevo.
async function nactiSeznam() {
  const polozky = await (await fetch("/api/konverzace")).json();
  seznamKonverzaci.innerHTML = "";

  for (const polozka of polozky) {
    const li = document.createElement("li");
    if (polozka.id === aktualniId) li.classList.add("aktivni");
    li.innerHTML = `<span class="nazev" title="${bezpecnyText(polozka.datum)}">${bezpecnyText(polozka.nazev)}</span>
                    <button class="smazat" type="button" title="Smazat">×</button>`;
    li.querySelector(".nazev").addEventListener("click", () => otevriKonverzaci(polozka.id));
    li.querySelector(".smazat").addEventListener("click", () => smazKonverzaci(polozka));
    seznamKonverzaci.appendChild(li);
  }
}

// Otevře uloženou konverzaci a vykreslí její zprávy.
async function otevriKonverzaci(id) {
  const odpoved = await fetch(`/api/konverzace/${id}`);
  if (!odpoved.ok) return;
  const data = await odpoved.json();

  aktualniId = id;
  historie = data.zpravy;
  konverzace.innerHTML = "";
  for (const zprava of historie) {
    if (zprava.role === "user") pridejZpravu("ja", "Ty", zprava.content);
    else pridejZpravu("", zprava.model || "asistent", zprava.content, zprava.zdroje);
  }
  await nactiSeznam();
}

async function smazKonverzaci(polozka) {
  if (!confirm(`Smazat konverzaci „${polozka.nazev}“?`)) return;
  await fetch(`/api/konverzace/${polozka.id}`, { method: "DELETE" });
  if (polozka.id === aktualniId) novaKonverzace();
  await nactiSeznam();
}

function novaKonverzace() {
  historie = [];
  aktualniId = crypto.randomUUID();
  konverzace.innerHTML = '<p class="uvod">Nová konverzace. Napiš zprávu.</p>';
  nactiSeznam();
  vstup.focus();
}

document.getElementById("nova").addEventListener("click", novaKonverzace);

// ---------- Osobnosti ----------

const oknoOsobnosti = document.getElementById("okno-osobnosti");
const poleOsobnosti = document.getElementById("pole-osobnosti");
const VSE = "*"; // stejný klíč jako VSE v app/osobnosti.py

// Otevře okno a vyplní pole: jedno pro všechny modely + jedno pro každý model.
async function otevriOsobnosti() {
  const ulozene = await (await fetch("/api/osobnosti")).json();
  const modely = [...vyberModelu.options].map((o) => o.value).filter((v) => v !== "auto");

  poleOsobnosti.innerHTML = "";
  for (const klic of [VSE, ...modely]) {
    const label = document.createElement("label");
    label.textContent = klic === VSE ? "Všechny modely" : klic;
    const pole = document.createElement("textarea");
    pole.rows = 2;
    pole.dataset.model = klic; // data-model="gemma3:4b" – podle toho pole poznáme při ukládání
    pole.value = ulozene[klic] || "";
    pole.placeholder = klic === VSE ? "např. Odpovídej vždy česky." : "např. Buď stručný a přátelský.";
    label.appendChild(pole);
    poleOsobnosti.appendChild(label);
  }
  oknoOsobnosti.showModal();
}

async function ulozOsobnosti() {
  const data = {};
  for (const pole of poleOsobnosti.querySelectorAll("textarea")) {
    if (pole.value.trim()) data[pole.dataset.model] = pole.value.trim();
  }
  await fetch("/api/osobnosti", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

document.getElementById("otevrit-osobnosti").addEventListener("click", otevriOsobnosti);
document.getElementById("zavrit-osobnosti").addEventListener("click", () => oknoOsobnosti.close());
document.getElementById("formular-osobnosti").addEventListener("submit", async (udalost) => {
  udalost.preventDefault();
  await ulozOsobnosti();
  oknoOsobnosti.close();
});

nactiModely();
nactiSeznam();
