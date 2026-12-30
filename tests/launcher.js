// MCP clients start servers with cross-spawn, without a shell. Check that works on every system,
// from a path with a dot and a space in it, like a real plugin folder.
const spawn = require("cross-spawn");
const fs = require("fs");
const os = require("os");
const path = require("path");
const dir = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "idx-")), ".claude dir", "scripts");
fs.cpSync(path.join(__dirname, "../skills/blackstar-idx-floor-setup/scripts"), dir, { recursive: true });
const p = spawn(path.join(dir, "mcp_launcher"), [], { stdio: ["pipe", "pipe", "inherit"], shell: false });
let out = "";
p.on("error", (e) => { console.error(e); process.exit(1); });
p.stdout.on("data", (d) => (out += d));
p.on("close", () => {
  const ok = out.trim().split("\n").length === 1 && JSON.parse(out).result.serverInfo.name === "idx-floor";
  console.log(ok ? "launcher works" : "unexpected output: " + out);
  process.exit(ok ? 0 : 1);
});
p.stdin.end('{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18"}}\n');
