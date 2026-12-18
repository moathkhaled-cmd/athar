// The browser runs the same Flask routes using a separate database per worker.
const cdn = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
async function start() {
  importScripts(cdn + "pyodide.js");
  const runtime = await loadPyodide({indexURL: cdn});
  const [archive, bridge] = await Promise.all([
    fetch("demo.zip" + self.location.search).then(response => response.arrayBuffer()),
    fetch("browser.py" + self.location.search).then(response => response.text()),
    runtime.loadPackage(["sqlite3", "ssl", "hashlib"])
  ]);
  runtime.unpackArchive(new Uint8Array(archive), "zip");
  runtime.runPython(bridge);
  return runtime.globals.get("visit");
}

let ready;
self.onmessage = async ({data}) => {
  try {
    ready ??= start();
    const visit = await ready;
    self.postMessage(JSON.parse(visit(JSON.stringify(data))));
  } catch (error) {
    console.error(error);
    self.postMessage({error: true});
  }
};
