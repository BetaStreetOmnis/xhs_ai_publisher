# Remote MCP gateway

The tracked gateway source is `deploy/remote_mcp_server.py`. It forwards poster tools to the local web service and stops before any final publication action.

## Public endpoints

- MCP endpoint: `https://api.xhs.otterview.ai/xhs/mcp`
- Website guide: `https://xhs.koudaimao.top/guide#web-mcp`

The gateway enables DNS rebinding protection. Its host and origin allowlists include the API hostname and the website hostname. Keep the public host, origin and `PUBLIC_BASE` values together when changing a domain. Do not accept arbitrary `Host` or forwarded headers.

## Run

Use a dedicated virtual environment with the MCP gateway dependencies. The local backend must listen on `127.0.0.1` or `localhost` and is configured with `XHS_MCP_BACKEND_URL`.

```bash
XHS_MCP_BACKEND_URL=http://127.0.0.1:8800 python deploy/remote_mcp_server.py
```

The public reverse proxy must forward `/xhs/mcp` to the gateway and preserve HTTPS. A plain browser GET can return `406 Not Acceptable` because Streamable HTTP clients must request `text/event-stream`. That response means the route reached the MCP gateway.
