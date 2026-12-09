# Vendedor viajero con un algoritmo genético (Python + HTML)

Aplicativo web que resuelve el problema del vendedor viajero (TSP) con un **algoritmo genético programado en Python**. El código Python se ejecuta dentro del navegador con [Pyodide](https://pyodide.org), así que la página se publica en GitHub Pages sin servidor.

## Archivos
| Archivo | Qué es |
|---|---|
| `index.html` | Interfaz: matriz de costos editable, parámetros, ruta óptima sobre el mapa de Colombia (Leaflet + OpenStreetMap) y gráfica de convergencia |
| `worker.js` | Carga Python (Pyodide) en segundo plano y ejecuta el algoritmo |
| `tsp_genetico.py` | **El algoritmo genético** (selección por torneo, cruce OX, mutación, elitismo, 2-opt opcional) |
| `tsp_algoritmo_genetico.ipynb` | Notebook de Colab: ejecución, gráficas y validación contra el óptimo exacto (Held-Karp) |
| `matriz_colombia.csv` | Ejemplo de matriz 20×20 para probar «Importar CSV» |
| `.nojekyll` | Le indica a GitHub Pages que publique los archivos tal cual (sin Jekyll) |

## Probar en local
```
cd tsp-genetico
python -m http.server 8000
```
Abrir http://localhost:8000. Con doble clic no funciona: el navegador bloquea el *worker* con `file://`.

## Publicar
Sube los archivos (incluido `.nojekyll`) a un repositorio público de GitHub y activa **Settings → Pages → main / root**.

- La página necesita internet: Pyodide se descarga de jsDelivr, Leaflet de cdnjs y las teselas del mapa de OpenStreetMap. Si Leaflet no carga, la ruta se dibuja igual en un canvas sin mapa de fondo.
- GitHub Pages guarda los archivos en caché unos 10 minutos. Al publicar cambios en `worker.js` o `tsp_genetico.py`, sube la constante `VERSION` en `index.html` (y el `?v=` de `worker.js`) para que el navegador descargue la versión nueva.

## Mapa
Con las «20 capitales de Colombia», la ruta se dibuja sobre un mapa real (Leaflet, © colaboradores de OpenStreetMap). Mientras el algoritmo evoluciona, el mapa muestra en línea punteada la mejor ruta del momento. Al terminar, cada ciudad muestra su número de parada, y al pasar el cursor por una ciudad o un tramo de la lista se resalta en el mapa y en la matriz. Con ciudades aleatorias o una matriz importada (sin coordenadas), la ruta se dibuja en un plano o en un diagrama circular.

## Formato del CSV
Primera fila y primera columna con los nombres de las ciudades, separador `;` o `,`:
```
;A;B;C
A;0;12;30
B;12;0;8
C;30;8;0
```
