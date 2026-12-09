/* Regenerate src/panel-css.js from src/panel.css.
 * HANDOVER §5 warns that panel CSS contains characters that shell heredocs and
 * Python string literals mangle — so this does the escaping in Node, via
 * JSON.stringify, which is the only safe way to embed it.
 *   node tools/build-css.js
 */
const fs = require("fs");
const path = require("path");
const root = path.join(__dirname, "..");
const css = fs.readFileSync(path.join(root, "src", "panel.css"), "utf8");
const out =
  "/* Generated from panel.css — do not edit by hand.\n" +
  "   Regenerate with: node tools/build-css.js\n" +
  "   Inlined so the panel never depends on a fetch that a page CSP could block. */\n\n" +
  "var PD_CSS = " + JSON.stringify(css) + ";\n";
fs.writeFileSync(path.join(root, "src", "panel-css.js"), out);
console.log(`panel-css.js regenerated (${css.length} chars of CSS)`);
