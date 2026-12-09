/* Extracts U.formatStudyProbe from ui.js and runs it headlessly, so the exact
 * text the user will paste can be reviewed without a browser. */
const fs = require("fs"), path = require("path");
module.exports = function (PD, res) {
  const ui = fs.readFileSync(path.join(__dirname, "..", "src", "ui.js"), "utf8");
  const start = ui.indexOf("U.formatStudyProbe = function");
  const end = ui.indexOf("\n};", start) + 3;
  const U = {};
  // eslint-disable-next-line no-new-func
  new Function("U", "PD", ui.slice(start, end))(U, PD);
  return U.formatStudyProbe(res);
};
