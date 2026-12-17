const TEXT = {
  es: {
    title: "Pregúntale al blog",
    subtitle: "Respuestas basadas en los artículos de eduardotelaya.com",
    smallModel: "Esta demo usa un modelo muy pequeño: revisa los artículos para confirmar.",
    mode: "Estrategia",
    traditional: "RAG clásico",
    agentic: "RAG agéntico",
    evaluated: "RAG con juez",
    adaptive: "RAG adaptativo",
    ask: "Preguntar",
    placeholder: "Escribe tu pregunta…",
    working: "Buscando y respondiendo…",
    sources: "Artículos",
    searches: "Búsquedas",
    evaluation: "Evaluación",
    regenerations: "Correcciones",
    error: "No se pudo obtener una respuesta. Inténtalo de nuevo.",
    examples: [
      "¿Cómo configuro Apache Solr con DDEV?",
      "¿Qué es el chunking y por qué importa en RAG?",
      "¿Cómo configuro PHPUnit en Drupal y cómo activo Xdebug en PhpStorm?",
      "¿Cuál es la capital de Australia?",
    ],
  },
  en: {
    title: "Ask the blog",
    subtitle: "Answers based on the posts at eduardotelaya.com",
    smallModel: "This demo runs a very small model, so check the posts to confirm.",
    mode: "Strategy",
    traditional: "Traditional RAG",
    agentic: "Agentic RAG",
    evaluated: "RAG + Judge",
    adaptive: "Adaptive RAG",
    ask: "Ask",
    placeholder: "Type your question…",
    working: "Searching and answering…",
    sources: "Posts",
    searches: "Searches",
    evaluation: "Evaluation",
    regenerations: "Corrections",
    error: "Could not get an answer. Please try again.",
    examples: [
      "How do I set up Apache Solr with DDEV?",
      "What is chunking and why does it matter in RAG?",
      "How do I configure PHPUnit in Drupal, and how do I enable Xdebug in PhpStorm?",
      "What is the capital of Australia?",
    ],
  },
}[document.documentElement.lang];

const form = document.querySelector("#form");
const input = document.querySelector("#question");
const button = form.querySelector("button");
const conversation = document.querySelector("#conversation");
const examples = document.querySelector("#examples");

function element(tag, className, text = "") {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

function append(node) {
  conversation.append(node);
  node.scrollIntoView({ behavior: "smooth", block: "start" });
  return node;
}

// The model's answer is untrusted: convert its Markdown, then sanitize the HTML.
function renderMarkdown(markdown) {
  const node = element("div", "answer-text");
  node.innerHTML = DOMPurify.sanitize(marked.parse(markdown));
  return node;
}

function renderList(title, items, listTag = "ol") {
  const section = element("section", "details");
  const list = element(listTag, "");
  list.append(...items);
  section.append(element("h2", "", title), list);
  return section;
}

function renderReference({ title, url }) {
  const item = element("li", "");
  const link = element("a", "", title);
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener";
  item.append(link);
  return item;
}

function renderAnswer(card, label, seconds, result) {
  const { answer, references, searches, strategy, evaluation, regenerations } = result;
  const mode = strategy ? `${label} → ${TEXT[strategy]}` : label;
  card.replaceChildren(element("p", "meta", `${mode} · ${seconds} s`), renderMarkdown(answer));
  if (references.length) {
    card.append(renderList(TEXT.sources, references.map(renderReference)));
  }
  card.append(renderList(TEXT.searches, searches.map((query) => element("li", "", query))));
  if (evaluation) {
    const verdict = [
      `${evaluation.status}: ${evaluation.feedback}`,
      `${TEXT.regenerations}: ${regenerations}`,
    ];
    card.append(renderList(TEXT.evaluation, verdict.map((line) => element("li", "", line)), "ul"));
  }
}

async function ask(question) {
  const mode = form.querySelector("input[name=mode]:checked");
  const label = mode.nextElementSibling.textContent;
  examples.remove();
  append(element("p", "question", question));
  const card = append(element("article", "answer", TEXT.working));
  const startedAt = performance.now();
  button.disabled = true;

  try {
    const response = await fetch(mode.value, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const seconds = ((performance.now() - startedAt) / 1000).toFixed(1);
    renderAnswer(card, label, seconds, await response.json());
  } catch (error) {
    console.error(error);
    card.textContent = TEXT.error;
  } finally {
    button.disabled = false;
    input.focus();
  }
}

for (const node of document.querySelectorAll("[data-text]")) {
  node.textContent = TEXT[node.dataset.text];
}
input.placeholder = TEXT.placeholder;
input.setAttribute("aria-label", TEXT.placeholder);

// The third example needs two searches, so it only suits the other modes.
const traditionalOnly = document.documentElement.dataset.traditionalOnly === "true";
form.querySelector("fieldset").hidden = traditionalOnly;
if (traditionalOnly) document.querySelector("header").append(element("p", "", TEXT.smallModel));

for (const example of traditionalOnly ? TEXT.examples.toSpliced(2, 1) : TEXT.examples) {
  const option = element("button", "example", example);
  option.type = "button";
  option.addEventListener("click", () => ask(example));
  examples.append(option);
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = input.value.trim();
  if (question.length < 2 || button.disabled) return;
  input.value = "";
  ask(question);
});
