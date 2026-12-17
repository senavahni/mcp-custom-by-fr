// Exercise the actual Dashboard build against an independently running MCP.
const path = require('node:path');
const { createRequire } = require('node:module');
const fromDashboard = createRequire(path.resolve(process.argv[2], 'package.json'));
const { Client } = fromDashboard('@modelcontextprotocol/sdk/client/index.js');
const { StreamableHTTPClientTransport } = fromDashboard('@modelcontextprotocol/sdk/client/streamableHttp.js');
const { McpClientService } = fromDashboard('./dist/modules/agent-runs/mcp-client.service.js');

async function main() {
  const url = new URL(process.env.MCP_SMOKE_URL);
  const key = process.env.MCP_SMOKE_KEY;
  if (!key) throw new Error('MCP_SMOKE_KEY is required');
  const client = new Client({ name: 'marketing-dashboard-smoke', version: '1.0' });
  try {
    await client.connect(new StreamableHTTPClientTransport(url, {
      requestInit: { headers: { Authorization: 'Bearer ' + key } },
    }));
    const { tools } = await client.listTools();
    if (!tools.some(t => t.name === 'job_list')) throw new Error('job_list unavailable');
    console.log('Discovery OK:', tools.map(t => t.name).join(', '));
  } finally {
    await client.close();
  }
  const service = new McpClientService({ env: { MCP_SERVER_URL: url.href, MCP_SERVER_API_KEY: key } });
  await service.callTool('job_list', {}, 15000);
  console.log('Dashboard job_list OK');
}
main().catch(err => { console.error(err.name); process.exitCode = 1; });
