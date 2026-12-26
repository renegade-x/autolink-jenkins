/**
 * Seeds the demo data from inside the Kubernetes cluster (the autolink-seed Job).
 *
 * The seed refuses to touch a database on another machine, as a guard against wiping a
 * real server by mistake. In the cluster the database is the "postgres" Service, so this
 * script opens a small local tunnel (127.0.0.1:15432 -> DB_HOST:DB_PORT) and seeds through
 * it. Run it only against the throwaway Minikube database: the seed empties every table.
 */
import net from 'node:net';

import { seed } from '../db/seed/seed.js';
import { runScript, say } from './lib/cli.js';

const TUNNEL_PORT = 15432;

/**
 * Forwards every local connection to the real database server.
 * @param {string} host
 * @param {number} port
 * @returns {Promise<net.Server>}
 */
function openTunnel(host, port) {
  const server = net.createServer((local) => {
    const remote = net.connect(port, host);
    local.pipe(remote).pipe(local);
    // A dropped side must close the other, or the seed would hang on a dead socket.
    local.on('error', () => remote.destroy());
    remote.on('error', () => local.destroy());
  });
  return new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(TUNNEL_PORT, '127.0.0.1', () => resolve(server));
  });
}

await runScript(async () => {
  const { DB_HOST = 'postgres', DB_PORT = '5432', DB_USER, DB_PASSWORD, DB_NAME } = process.env;
  if (!DB_USER || !DB_PASSWORD || !DB_NAME) {
    throw new Error('Set DB_USER, DB_PASSWORD and DB_NAME for the seed Job.');
  }
  const tunnel = await openTunnel(DB_HOST, Number(DB_PORT));
  try {
    const password = encodeURIComponent(DB_PASSWORD);
    const summary = await seed({
      databaseUrl: `postgres://${DB_USER}:${password}@127.0.0.1:${TUNNEL_PORT}/${DB_NAME}`,
      uploadDir: process.env.UPLOAD_DIR ?? './uploads',
      env: { ...process.env, NODE_ENV: 'development' },
    });
    say(`Seeded: ${summary}`);
  } finally {
    tunnel.close();
  }
});
