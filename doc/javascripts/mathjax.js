// MathJax setup for the documentation site (mkdocs.yml); the math is written
// for GitHub, as $…$ inline and $$…$$ blocks, and arithmatex passes it through.
window.MathJax = {
  loader: { load: ["[tex]/color"] },
  tex: {
    packages: { "[+]": ["color"] },
    inlineMath: [["\\(", "\\)"]],
    displayMath: [["\\[", "\\]"]],
    processEscapes: true,
    processEnvironments: true
  },
  options: {
    ignoreHtmlClass: ".*|",
    processHtmlClass: "arithmatex"
  }
};

// The first page load can fire before MathJax has started; MathJax then
// typesets that page itself, so there is nothing to reset yet.
document$.subscribe(() => {
  if (!MathJax.startup || !MathJax.startup.output) return;
  MathJax.startup.output.clearCache();
  MathJax.typesetClear();
  MathJax.texReset();
  MathJax.typesetPromise();
});
