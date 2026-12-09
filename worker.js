// Web Worker: ejecuta Python (Pyodide) en segundo plano para que la página no se congele
const PYODIDE = "https://cdn.jsdelivr.net/npm/pyodide@0.29.5/";
importScripts(PYODIDE + "pyodide.js");

let py = null;
const listo = (async () => {
  py = await loadPyodide({ indexURL: PYODIDE });
  const codigo = await (await fetch("tsp_genetico.py?v=2", { cache: "no-store" })).text();
  py.FS.writeFile("tsp_genetico.py", codigo);
  py.runPython("import tsp_genetico");
  const version = py.runPython("import sys; sys.version.split()[0]");
  postMessage({ tipo: "listo", version });
})().catch(err => postMessage({ tipo: "error", mensaje: String(err) }));

// Python llama a esta función para reportar el progreso de cada generación
self.reportar = (corrida, gen, mejor, promedio) =>
  postMessage({ tipo: "progreso", corrida, gen, mejor, promedio });

// ...y a esta cada vez que encuentra una ruta mejor (para dibujarla en vivo)
self.reportar_ruta = (corrida, ruta, costo) =>
  postMessage({ tipo: "ruta", corrida, ruta: JSON.parse(ruta), costo });

onmessage = async (e) => {
  await listo;
  if (!py) return;
  try {
    py.globals.set("datos", py.toPy(e.data));
    const json = py.runPython(`
import json, js
import tsp_genetico as t
params = dict(datos["params"])
r = t.resolver(datos["matriz"],
               callback=lambda c, g, b, p: js.reportar(c, g, b, p),
               callback_ruta=lambda c, r, b: js.reportar_ruta(c, json.dumps(r), b),
               **params)
json.dumps(r)
`);
    postMessage({ tipo: "resultado", resultado: JSON.parse(json) });
  } catch (err) {
    postMessage({ tipo: "error", mensaje: String(err.message || err) });
  }
};
