"""
Algoritmo genético para el Problema del Vendedor Viajero (TSP).

El vendedor debe visitar todas las ciudades una sola vez y volver a la ciudad de
inicio, recorriendo la menor distancia (costo) posible.

Representación
    Cada individuo (cromosoma) es una RUTA: una permutación de las ciudades,
    por ejemplo [0, 7, 3, 12, ...]. El regreso a la ciudad inicial es implícito.

Operadores
    - Aptitud:   costo total de la ruta (menor es mejor).
    - Selección: torneo de k individuos.
    - Cruce:     Order Crossover (OX), que mantiene la permutación válida.
    - Mutación:  inversión de un tramo de la ruta.
    - Elitismo:  las mejores rutas pasan intactas a la siguiente generación.
    - Opcional:  mejora local 2-opt (algoritmo "memético").

La matriz de costos puede ser asimétrica: matriz[i][j] es el costo de ir de i a j.
Solo usa la biblioteca estándar de Python, así que corre igual en Colab, en la
terminal y dentro del navegador (Pyodide).
"""
import math
import random
import time


# --------------------------------------------------------------------------
# Datos de ejemplo: 20 capitales de Colombia
# --------------------------------------------------------------------------
CIUDADES_COLOMBIA = [
    # nombre,           latitud, longitud
    ("Bogotá",           4.711, -74.072),
    ("Medellín",         6.244, -75.581),
    ("Cali",             3.452, -76.532),
    ("Barranquilla",    10.964, -74.796),
    ("Cartagena",       10.391, -75.479),
    ("Santa Marta",     11.241, -74.199),
    ("Cúcuta",           7.894, -72.508),
    ("Bucaramanga",      7.119, -73.123),
    ("Pereira",          4.814, -75.694),
    ("Manizales",        5.070, -75.514),
    ("Armenia",          4.534, -75.681),
    ("Ibagué",           4.439, -75.232),
    ("Neiva",            2.936, -75.289),
    ("Pasto",            1.214, -77.281),
    ("Popayán",          2.444, -76.614),
    ("Villavicencio",    4.142, -73.627),
    ("Tunja",            5.535, -73.368),
    ("Montería",         8.748, -75.881),
    ("Sincelejo",        9.304, -75.398),
    ("Valledupar",      10.463, -73.253),
]


def distancia_km(lat1, lon1, lat2, lon2):
    """Distancia en línea recta sobre la Tierra (fórmula de Haversine)."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def matriz_colombia():
    """Matriz 20x20 de distancias (km, redondeadas) entre las capitales."""
    n = len(CIUDADES_COLOMBIA)
    return [[0 if i == j else round(distancia_km(*CIUDADES_COLOMBIA[i][1:], *CIUDADES_COLOMBIA[j][1:]))
             for j in range(n)] for i in range(n)]


# --------------------------------------------------------------------------
# Funciones básicas
# --------------------------------------------------------------------------
def costo_ruta(ruta, matriz):
    """Costo total de recorrer la ruta y volver al inicio."""
    n = len(ruta)
    return sum(matriz[ruta[i]][ruta[(i + 1) % n]] for i in range(n))


def ruta_aleatoria(n, rng):
    ruta = list(range(n))
    rng.shuffle(ruta)
    return ruta


def rotar(ruta, inicio):
    """Reordena el ciclo para que empiece en la ciudad 'inicio'."""
    k = ruta.index(inicio)
    return ruta[k:] + ruta[:k]


# --------------------------------------------------------------------------
# Operadores genéticos
# --------------------------------------------------------------------------
def seleccion_torneo(poblacion, costos, k, rng):
    """Escoge k individuos al azar y devuelve el de menor costo."""
    competidores = rng.sample(range(len(poblacion)), k)
    ganador = min(competidores, key=lambda i: costos[i])
    return poblacion[ganador]


def cruce_ox(padre1, padre2, rng):
    """Order Crossover (OX).

    1. Copia un tramo aleatorio del padre 1 en la misma posición del hijo.
    2. Completa los espacios con las ciudades del padre 2, en el orden en que
       aparecen, saltando las que ya están. Así ninguna ciudad se repite.
    """
    n = len(padre1)
    a, b = sorted(rng.sample(range(n), 2))
    hijo = [None] * n
    hijo[a:b + 1] = padre1[a:b + 1]
    usados = set(hijo[a:b + 1])
    resto = [c for c in padre2[b + 1:] + padre2[:b + 1] if c not in usados]
    posiciones = list(range(b + 1, n)) + list(range(0, a))
    for pos, ciudad in zip(posiciones, resto):
        hijo[pos] = ciudad
    return hijo


def mutacion_inversion(ruta, rng):
    """Invierte el orden de un tramo aleatorio de la ruta."""
    a, b = sorted(rng.sample(range(len(ruta)), 2))
    ruta[a:b + 1] = reversed(ruta[a:b + 1])
    return ruta


def mutacion_insercion(ruta, rng):
    """Saca una ciudad de su posición y la inserta en otra."""
    a, b = rng.sample(range(len(ruta)), 2)
    ruta.insert(b, ruta.pop(a))
    return ruta


def mutacion_intercambio(ruta, rng):
    """Intercambia dos ciudades de la ruta."""
    a, b = rng.sample(range(len(ruta)), 2)
    ruta[a], ruta[b] = ruta[b], ruta[a]
    return ruta


def mutar(ruta, rng):
    """Aplica uno de los tres tipos de mutación, escogido al azar."""
    r = rng.random()
    if r < 0.6:
        return mutacion_inversion(ruta, rng)
    if r < 0.85:
        return mutacion_insercion(ruta, rng)
    return mutacion_intercambio(ruta, rng)


def mejora_2opt(ruta, matriz):
    """Mejora local 2-opt: invierte tramos mientras eso reduzca el costo.

    Recalcula el costo completo, así que también funciona con matrices
    asimétricas (donde ir de A a B no cuesta lo mismo que de B a A).
    """
    mejor, mejor_costo = ruta[:], costo_ruta(ruta, matriz)
    mejoro = True
    while mejoro:
        mejoro = False
        for i in range(1, len(mejor) - 1):
            for j in range(i + 1, len(mejor)):
                candidata = mejor[:i] + mejor[i:j + 1][::-1] + mejor[j + 1:]
                c = costo_ruta(candidata, matriz)
                if c < mejor_costo - 1e-9:
                    mejor, mejor_costo, mejoro = candidata, c, True
    return mejor


def vecino_mas_cercano(matriz, inicio=0):
    """Heurística voraz, como punto de comparación: ir siempre a la ciudad más cercana."""
    n = len(matriz)
    ruta, pendientes = [inicio], set(range(n)) - {inicio}
    while pendientes:
        actual = ruta[-1]
        siguiente = min(pendientes, key=lambda c: matriz[actual][c])
        ruta.append(siguiente)
        pendientes.remove(siguiente)
    return ruta


# --------------------------------------------------------------------------
# Algoritmo genético
# --------------------------------------------------------------------------
def algoritmo_genetico(matriz, poblacion=200, generaciones=600, prob_cruce=0.9,
                       prob_mutacion=0.2, torneo=3, elitismo=2, sembrar_vecino=True,
                       usar_2opt=False, semilla=None, inicio=0, callback=None, cada=5,
                       callback_ruta=None):
    """Resuelve el TSP con un algoritmo genético.

    Parámetros
        matriz         lista de listas n x n con el costo de ir de i a j.
        poblacion      número de rutas por generación.
        generaciones   número de iteraciones.
        prob_cruce     probabilidad de cruzar dos padres (si no, se copia uno).
        prob_mutacion  probabilidad de mutar cada hijo.
        torneo         tamaño del torneo de selección.
        elitismo       cuántas de las mejores rutas pasan sin cambios.
        sembrar_vecino incluye en la población inicial las rutas del "vecino más
                       cercano" desde cada ciudad (el resto son aleatorias).
        usar_2opt      aplica la mejora local 2-opt a la mejor ruta cada 10 generaciones.
        semilla        número para repetir exactamente el mismo resultado.
        inicio         ciudad donde empieza y termina la ruta mostrada.
        callback       función(gen, mejor_costo, costo_promedio) para reportar el progreso.
        callback_ruta  (opcional) función(ruta, costo) que recibe la mejor ruta cada
                       vez que mejora (se revisa con la misma frecuencia que callback).

    Devuelve un diccionario con la mejor ruta, su costo y el historial.
    """
    n = len(matriz)
    if n < 3:
        raise ValueError("Se necesitan al menos 3 ciudades")
    rng = random.Random(semilla)
    t0 = time.perf_counter()

    # 1. Población inicial: rutas al azar (y, si se pide, algunas rutas voraces)
    pob = []
    if sembrar_vecino:
        pob = [vecino_mas_cercano(matriz, c) for c in range(min(n, poblacion // 4))]
    pob += [ruta_aleatoria(n, rng) for _ in range(poblacion - len(pob))]
    costos = [costo_ruta(r, matriz) for r in pob]

    mejor_i = min(range(poblacion), key=lambda i: costos[i])
    mejor_ruta, mejor_costo, gen_mejor = pob[mejor_i][:], costos[mejor_i], 0
    hist_mejor, hist_prom = [mejor_costo], [sum(costos) / poblacion]
    costo_reportado = None
    if callback_ruta:
        callback_ruta(rotar(mejor_ruta, inicio), mejor_costo)
        costo_reportado = mejor_costo

    for gen in range(1, generaciones + 1):
        # 2. Elitismo: las mejores rutas pasan directo
        orden = sorted(range(poblacion), key=lambda i: costos[i])
        nueva = [pob[i][:] for i in orden[:elitismo]]
        vistos = {tuple(r) for r in nueva}

        # 3. Selección + cruce + mutación hasta completar la población
        while len(nueva) < poblacion:
            p1 = seleccion_torneo(pob, costos, torneo, rng)
            p2 = seleccion_torneo(pob, costos, torneo, rng)
            hijo = cruce_ox(p1, p2, rng) if rng.random() < prob_cruce else p1[:]
            if rng.random() < prob_mutacion:
                mutar(hijo, rng)
            # Diversidad: si el hijo ya existe en la nueva generación, se muta
            # para evitar que la población se llene de copias (convergencia prematura)
            intentos = 0
            while tuple(hijo) in vistos and intentos < 5:
                mutar(hijo, rng)
                intentos += 1
            vistos.add(tuple(hijo))
            nueva.append(hijo)

        pob = nueva
        # 4. Mejora local opcional sobre la mejor ruta (algoritmo memético)
        if usar_2opt and gen % 10 == 0:
            pob[0] = mejora_2opt(pob[0], matriz)
        costos = [costo_ruta(r, matriz) for r in pob]

        # 5. Guardar la mejor ruta encontrada hasta ahora
        i = min(range(poblacion), key=lambda k: costos[k])
        if costos[i] < mejor_costo - 1e-9:
            mejor_ruta, mejor_costo, gen_mejor = pob[i][:], costos[i], gen
        hist_mejor.append(mejor_costo)
        hist_prom.append(sum(costos) / poblacion)

        if callback and (gen % cada == 0 or gen == generaciones):
            callback(gen, mejor_costo, hist_prom[-1])
        if callback_ruta and (gen % cada == 0 or gen == generaciones) and mejor_costo != costo_reportado:
            callback_ruta(rotar(mejor_ruta, inicio), mejor_costo)
            costo_reportado = mejor_costo

    if usar_2opt:
        pulida = mejora_2opt(mejor_ruta, matriz)
        if costo_ruta(pulida, matriz) < mejor_costo - 1e-9:
            mejor_ruta, mejor_costo, gen_mejor = pulida, costo_ruta(pulida, matriz), generaciones
            hist_mejor[-1] = mejor_costo

    mejor_ruta = rotar(mejor_ruta, inicio)
    return {
        "ruta": mejor_ruta,
        "costo": mejor_costo,
        "tramos": [matriz[mejor_ruta[i]][mejor_ruta[(i + 1) % n]] for i in range(n)],
        "generacion_mejor": gen_mejor,
        "historial_mejor": hist_mejor,
        "historial_promedio": hist_prom,
        "tiempo_s": time.perf_counter() - t0,
        "evaluaciones": poblacion * (generaciones + 1),
    }


def resolver(matriz, corridas=1, semilla=None, callback=None, callback_ruta=None, **parametros):
    """Ejecuta el algoritmo genético varias veces (con semillas distintas) y
    devuelve la mejor ruta. Varias corridas independientes reducen el riesgo de
    quedarse en un óptimo local.

    callback(corrida, gen, mejor_costo, costo_promedio) reporta el progreso.
    callback_ruta(corrida, ruta, costo) reporta la mejor ruta cuando mejora.
    """
    mejor, costos = None, []
    for k in range(corridas):
        s = None if semilla is None else semilla + k
        cb = (lambda g, b, p, k=k: callback(k + 1, g, b, p)) if callback else None
        cr = (lambda ruta, c, k=k: callback_ruta(k + 1, ruta, c)) if callback_ruta else None
        r = algoritmo_genetico(matriz, semilla=s, callback=cb, callback_ruta=cr, **parametros)
        costos.append(r["costo"])
        if mejor is None or r["costo"] < mejor["costo"]:
            mejor = r
            mejor["corrida"] = k + 1
    mejor["costos_corridas"] = costos
    mejor["vecino_mas_cercano"] = costo_ruta(vecino_mas_cercano(matriz, parametros.get("inicio", 0)), matriz)
    return mejor


# --------------------------------------------------------------------------
# Óptimo exacto (solo para validar; necesita numpy y n <= ~21)
# --------------------------------------------------------------------------
def optimo_exacto(matriz):
    """Programación dinámica de Held-Karp. Garantiza el óptimo, pero su costo
    crece como 2^n · n², por eso solo sirve para validar instancias pequeñas."""
    import numpy as np
    d = np.array(matriz, dtype=float)
    n = len(d)
    m = n - 1                                     # la ciudad 0 es el inicio fijo
    INF = float("inf")
    dp = np.full((1 << m, m), INF)
    padre = np.full((1 << m, m), -1, dtype=np.int8)
    for j in range(m):
        dp[1 << j, j] = d[0, j + 1]
    sub = d[1:, 1:]
    for mask in range(1, 1 << m):
        if mask & (mask - 1) == 0:
            continue
        js = [j for j in range(m) if mask >> j & 1]
        for j in js:
            prev = dp[mask ^ (1 << j)] + sub[:, j]
            k = int(np.argmin(prev))
            dp[mask, j], padre[mask, j] = prev[k], k
    completo = (1 << m) - 1
    final = dp[completo] + d[1:, 0]
    j = int(np.argmin(final))
    costo = float(final[j])
    ruta, mask = [], completo
    while j != -1:
        ruta.append(j + 1)
        j, mask = int(padre[mask, j]), mask ^ (1 << j)
    return [0] + ruta[::-1], costo


if __name__ == "__main__":
    nombres = [c[0] for c in CIUDADES_COLOMBIA]
    M = matriz_colombia()
    r = algoritmo_genetico(M, semilla=1, callback=lambda g, b, p: print(f"gen {g:4d}  mejor {b:7.0f} km") if g % 100 == 0 else None)
    print("\nRuta:", " → ".join(nombres[c] for c in r["ruta"] + [r["ruta"][0]]))
    print(f"Costo: {r['costo']} km | encontrada en la generación {r['generacion_mejor']} | {r['tiempo_s']:.2f} s")
