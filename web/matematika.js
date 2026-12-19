// Převod matematických vzorců z LaTeXu ($a \geq b$) na čitelný text (a ≥ b).
// Modely píšou vzorce v LaTeXu – jazyce pro sazbu matematiky. Bez převodu
// bys viděl dolary a zpětná lomítka. Tohle zvládne běžné školní vzorce;
// složité (matice, integrály s mezemi…) zůstanou čitelné, jen ne tak hezké.

const ZNAKY = {
  geq: "≥", ge: "≥", leq: "≤", le: "≤", neq: "≠", ne: "≠", approx: "≈", equiv: "≡",
  times: "×", cdot: "·", div: "÷", pm: "±", mp: "∓", infty: "∞",
  to: "→", rightarrow: "→", leftarrow: "←", Rightarrow: "⇒", Leftrightarrow: "⇔", iff: "⇔",
  in: "∈", notin: "∉", subset: "⊂", subseteq: "⊆", cup: "∪", cap: "∩", emptyset: "∅",
  forall: "∀", exists: "∃", neg: "¬", land: "∧", lor: "∨",
  sum: "Σ", prod: "∏", int: "∫", partial: "∂", nabla: "∇", degree: "°", circ: "°",
  alpha: "α", beta: "β", gamma: "γ", delta: "δ", epsilon: "ε", varepsilon: "ε", theta: "θ",
  lambda: "λ", mu: "μ", pi: "π", rho: "ρ", sigma: "σ", tau: "τ", phi: "φ", varphi: "φ",
  omega: "ω", Gamma: "Γ", Delta: "Δ", Theta: "Θ", Lambda: "Λ", Pi: "Π", Sigma: "Σ",
  Phi: "Φ", Omega: "Ω", ldots: "…", dots: "…", cdots: "⋯", quad: "  ", qquad: "    ",
  sin: "sin", cos: "cos", tan: "tan", log: "log", ln: "ln", lim: "lim", max: "max", min: "min",
};

const HORNI = { "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷",
  "8": "⁸", "9": "⁹", "+": "⁺", "-": "⁻", "=": "⁼", "(": "⁽", ")": "⁾", n: "ⁿ", i: "ⁱ", x: "ˣ" };
const DOLNI = { "0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄", "5": "₅", "6": "₆", "7": "₇",
  "8": "₈", "9": "₉", "+": "₊", "-": "₋", "=": "₌", "(": "₍", ")": "₎", n: "ₙ", i: "ᵢ", x: "ₓ",
  ",": "," };

// Převede text na horní/dolní index, když to jde pro všechny znaky; jinak ^(text).
function index(text, tabulka, znak) {
  const prevedeno = [...text].map((c) => tabulka[c]);
  if (prevedeno.every(Boolean)) return prevedeno.join("");
  return text.length === 1 ? znak + text : `${znak}(${text})`;
}

// Převede jeden vzorec (bez dolarů) na text.
function vzorecNaText(latex) {
  // 90^\circ nebo 90^{\circ} = 90 stupňů
  let s = latex.replace(/\^\s*\{?\s*\\circ\s*\}?/g, "°");
  const SKUPINA = "\\{([^{}]*)\\}"; // {něco} bez dalších závorek uvnitř

  // Opakujeme, dokud se něco mění – tak se zpracují i vnořené \frac{\sqrt{2}}{3}
  for (let i = 0; i < 10; i++) {
    const pred = s;
    s = s.replace(new RegExp("\\\\[dt]?frac" + SKUPINA + SKUPINA, "g"), (_, a, b) =>
      `${a.length > 1 ? `(${a})` : a}/${b.length > 1 ? `(${b})` : b}`);
    s = s.replace(new RegExp("\\\\sqrt" + SKUPINA, "g"), (_, a) => (a.length > 1 ? `√(${a})` : `√${a}`));
    s = s.replace(new RegExp("\\\\(?:text|mathrm|mathbf|mathit|operatorname)" + SKUPINA, "g"), "$1");
    s = s.replace(new RegExp("\\^" + SKUPINA, "g"), (_, a) => index(a, HORNI, "^"));
    s = s.replace(new RegExp("_" + SKUPINA, "g"), (_, a) => index(a, DOLNI, "_"));
    if (s === pred) break;
  }

  s = s.replace(/\^([0-9a-z+-])/gi, (_, a) => index(a, HORNI, "^"));
  s = s.replace(/_([0-9a-z])/gi, (_, a) => index(a, DOLNI, "_"));
  s = s.replace(/\\(left|right|displaystyle)\b/g, "");
  s = s.replace(/\\([a-zA-Z]+)/g, (cele, nazev) => ZNAKY[nazev] ?? nazev);
  s = s.replace(/\\[,;:! ]/g, " ");   // \, \; = mezery v LaTeXu
  s = s.replace(/\\([{}%$&#_])/g, "$1"); // \{ = obyčejná závorka
  s = s.replace(/[{}]/g, "");
  return s.trim();
}

// Najde v textu vzorce ($…$, $$…$$, \(…\), \[…\]) a nahradí je hezkým textem.
// Dostává text už „zabezpečený“ pro HTML, vrací HTML.
function prevedVzorce(html) {
  const zobraz = (latex, blok) =>
    `<span class="vzorec${blok ? " blok" : ""}">${vzorecNaText(latex)}</span>`;

  return html
    .replace(/\$\$([\s\S]+?)\$\$/g, (_, v) => zobraz(v, true))
    .replace(/\\\[([\s\S]+?)\\\]/g, (_, v) => zobraz(v, true))
    .replace(/\\\(([\s\S]+?)\\\)/g, (_, v) => zobraz(v, false))
    // $…$ jen když uvnitř není nový řádek a nezačíná/nekončí mezerou („stojí $5 a $10“ nechá být)
    .replace(/\$(?!\s)([^$\n]+?)(?<!\s)\$/g, (_, v) => zobraz(v, false));
}
