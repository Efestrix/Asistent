// Logika stránky: posílá zprávy serveru a zobrazuje odpovědi.

const vyberModelu = document.getElementById("model");
const konverzace = document.getElementById("konverzace");
const formular = document.getElementById("formular");
const vstup = document.getElementById("vstup");
const tlacitkoOdeslat = document.getElementById("odeslat");

let historie = []; // celá konverzace, posíláme ji serveru pokaždé celou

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

// Bloky ```kód``` zobrazí jako tmavý rámeček.
function naformatuj(text) {
  // \n* kolem bloku: prázdné řádky před a za rámečkem zahodíme, jinak by tam byla velká mezera
  return bezpecnyText(text).replace(/\n*```[\w+#-]*\n?([\s\S]*?)```\n*/g, "<pre><code>$1</code></pre>");
}

function pridejZpravu(trida, kdo, text) {
  konverzace.querySelector(".uvod")?.remove();
  const prvek = document.createElement("div");
  prvek.className = "zprava " + trida;
  prvek.innerHTML = `<span class="kdo">${bezpecnyText(kdo)}</span>` + naformatuj(text);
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
  const cekani = pridejZpravu("", "…", "Přemýšlím…");
  tlacitkoOdeslat.disabled = true;

  try {
    const odpoved = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model: vyberModelu.value, zpravy: historie }),
    });
    const data = await odpoved.json();
    cekani.remove();
    if (!odpoved.ok) throw new Error(data.detail);

    historie.push({ role: "assistant", content: data.odpoved });
    pridejZpravu("", data.model, data.odpoved);
  } catch (chyba) {
    cekani.remove();
    historie.pop(); // zprávu bez odpovědi zapomeneme
    pridejZpravu("chyba", "Chyba", chyba.message);
  } finally {
    tlacitkoOdeslat.disabled = false;
    vstup.focus();
  }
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

document.getElementById("nova").addEventListener("click", () => {
  historie = [];
  konverzace.innerHTML = '<p class="uvod">Nová konverzace. Napiš zprávu.</p>';
});

nactiModely();
