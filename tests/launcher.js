// MCP clients start servers with cross-spawn, without a shell. Check the one launcher works on every system.
const spawn = require("cross-spawn");
const path = require("path");
const file = path.join(__dirname, "../skills/blackstar-idx-floor-setup/scripts/mcp_launcher.cmd");
const p = spawn(file, [], { stdio: ["pipe", "pipe", "inherit"], shell: false });
let out = "";
p.on("error", (e) => { console.error(e); process.exit(1); });
p.stdout.on("data", (d) => (out += d));
p.on("close", () => {
  const ok = out.trim().split("\n").length === 1 && JSON.parse(out).result.serverInfo.name === "idx-floor";
  console.log(ok ? "launcher works" : "unexpected output: " + out);
  process.exit(ok ? 0 : 1);
});
p.stdin.end('{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18"}}\n');
