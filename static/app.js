// RankByAI frontend -- plain React via CDN (no build step, no JSX).
// Kept as a single component tree using React.createElement directly so the
// proof of concept needs no npm/webpack toolchain to run.
const { useState, useEffect, useCallback } = React;
const h = React.createElement;

const SAMPLE_URL = "https://hometownpizza.ca/";

function ScoreCircle(score) {
  const color = score >= 70 ? "#2f8f5b" : score >= 45 ? "#c98a1f" : "#b3492f";
  return h(
    "div",
    { className: "score-circle", style: { background: color } },
    score
  );
}

function EngineCard(result) {
  return h(
    "div",
    { className: "engine-card", key: result.engine },
    h(
      "div",
      { className: "engine-card-head" },
      h("span", { className: "engine-name" }, result.engine),
      h(
        "span",
        { className: "badge " + (result.mentioned ? "mentioned" : "not-mentioned") },
        result.mentioned ? "Mentioned" : "Not mentioned"
      )
    ),
    h("p", { className: "question" }, '"' + result.sample_question + '"'),
    h("p", null, result.summary),
    h("p", null, "Visibility score: " + result.visibility_score + "/100")
  );
}

function Recommendation(rec) {
  let fixNode = null;
  if (rec.fix_type === "code") {
    fixNode = h("pre", null, rec.fix);
  } else if (rec.fix_type === "faq") {
    fixNode = h(
      "div",
      null,
      rec.fix.map((item, i) =>
        h(
          "div",
          { className: "faq-item", key: i },
          h("div", { className: "q" }, item.question),
          h("p", { className: "a" }, item.answer)
        )
      )
    );
  } else {
    fixNode = h("p", null, rec.fix);
  }

  return h(
    "div",
    { className: "rec", key: rec.title },
    h("h4", null, rec.title),
    h("p", { className: "why" }, rec.why),
    fixNode
  );
}

function Report(report) {
  const audit = report.audit;
  return h(
    React.Fragment,
    null,
    report.used_fallback_sample &&
      h(
        "div",
        { className: "notice-banner" },
        report.fallback_reason ||
          "Live crawl failed, showing a cached sample audit instead."
      ),
    h(
      "div",
      { className: "card" },
      h(
        "div",
        { className: "score-row" },
        ScoreCircle(audit.overall_score),
        h(
          "div",
          { className: "score-meta" },
          h("h2", null, report.analysis.business_name),
          h(
            "p",
            null,
            audit.engines_mentioning +
              " of " +
              audit.engines_total +
              " AI engines mention this business · " +
              report.analysis.pages_crawled +
              " page(s) crawled · " +
              report.url
          )
        )
      ),
      h("div", { className: "engine-grid" }, audit.engine_results.map(EngineCard)),
      h(
        "p",
        { style: { fontSize: "12px", color: "#5c6b7a", marginTop: "16px" } },
        audit.note
      )
    ),
    h(
      "div",
      { className: "card" },
      h("h3", { className: "section-title" }, "Recommended fixes"),
      report.recommendations.map(Recommendation)
    )
  );
}

function HistoryTable({ history, onRerun }) {
  if (!history.length) {
    return h("p", { className: "empty-state" }, "No audits run yet.");
  }
  return h(
    "table",
    { className: "history" },
    h(
      "thead",
      null,
      h(
        "tr",
        null,
        h("th", null, "Business"),
        h("th", null, "URL"),
        h("th", null, "Score"),
        h("th", null, "Mentions"),
        h("th", null, "Run at"),
        h("th", null, "")
      )
    ),
    h(
      "tbody",
      null,
      history.map((entry) =>
        h(
          "tr",
          { key: entry.id },
          h("td", null, entry.analysis.business_name),
          h("td", null, entry.url),
          h("td", null, entry.audit.overall_score + "/100"),
          h("td", null, entry.audit.engines_mentioning + "/" + entry.audit.engines_total),
          h("td", null, new Date(entry.timestamp).toLocaleString()),
          h(
            "td",
            null,
            h("button", { onClick: () => onRerun(entry.url) }, "Re-run")
          )
        )
      )
    )
  );
}

function App() {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [report, setReport] = useState(null);
  const [history, setHistory] = useState([]);

  const loadHistory = useCallback(() => {
    fetch("/api/audits")
      .then((res) => res.json())
      .then(setHistory)
      .catch(() => {});
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const runAnalysis = useCallback(
    (targetUrl) => {
      setLoading(true);
      setError(null);
      fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: targetUrl }),
      })
        .then(async (res) => {
          const data = await res.json();
          if (!res.ok) throw new Error(data.detail || "Analysis failed.");
          return data;
        })
        .then((data) => {
          setReport(data);
          setUrl(data.url);
          loadHistory();
        })
        .catch((err) => setError(err.message))
        .finally(() => setLoading(false));
    },
    [loadHistory]
  );

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!url.trim()) return;
    runAnalysis(url.trim());
  };

  return h(
    "div",
    { className: "page" },
    h(
      "header",
      { className: "hero" },
      h("h1", null, "RankByAI"),
      h("p", null, "See how AI engines describe your business, then fix the gaps.")
    ),
    h(
      "div",
      { className: "card" },
      h(
        "form",
        { className: "analyze-form", onSubmit: handleSubmit },
        h("input", {
          type: "text",
          placeholder: "yourbusiness.com",
          value: url,
          onChange: (e) => setUrl(e.target.value),
        }),
        h("button", { type: "submit", disabled: loading }, loading ? "Analyzing..." : "Analyze")
      ),
      h(
        "div",
        { className: "sample-link" },
        "Don't have a URL handy? ",
        h(
          "button",
          { onClick: () => runAnalysis(SAMPLE_URL) },
          "Try the sample: " + SAMPLE_URL
        )
      )
    ),
    error && h("div", { className: "error-banner" }, error),
    report && Report(report),
    h(
      "div",
      { className: "card" },
      h("h3", { className: "section-title" }, "Monitoring dashboard"),
      h(
        "p",
        { style: { fontSize: "13px", color: "#5c6b7a", marginTop: 0 } },
        "Past audits, most recent first. Click Re-run to check a business again."
      ),
      h(HistoryTable, { history, onRerun: runAnalysis })
    ),
    h(
      "p",
      { className: "footer-note" },
      "Proof of concept -- AI engine responses are simulated from on-site signals, not live API calls."
    )
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(h(App));
