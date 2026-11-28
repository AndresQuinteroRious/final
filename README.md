# Simulación y Optimización del Sistema de Cobro de Parqueaderos
### *Centro Comercial Supercentro — Análisis de Redes de Colas M/M/1 y Modelado Estocástico*

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg?style=flat-square&logo=python)](https://www.python.org/)
[![NumPy](https://img.shields.io/badge/NumPy-Vectorized-013243.svg?style=flat-square&logo=numpy)](https://numpy.org/)
[![SciPy](https://img.shields.io/badge/SciPy-Statistical_Inference-8CAAE6.svg?style=flat-square&logo=scipy)](https://scipy.org/)
[![Matplotlib](https://img.shields.io/badge/Matplotlib-Publication_Quality-11557c.svg?style=flat-square)](https://matplotlib.org/)
[![Status](https://img.shields.io/badge/Status-Validated_&_Calibrated-success.svg?style=flat-square)]()

---

## Resumen Ejecutivo

Este repositorio alberga el marco de simulación por eventos discretos y recursión matricial de colas para el análisis de capacidad, congestión y nivel de servicio en los puntos de salida del centro comercial **Supercentro**. 

El sistema original opera con **3 cajeros de pago automático por punto de salida**, cada uno funcionando bajo un régimen independiente **$M/M/1$** con disciplina **FIFO**, sin posibilidad de cambio de fila ni abandono. A través de un diseño experimental riguroso —que incluye determinación del estado transitorio mediante el método de Welch, dimensionamiento iterativo del número de réplicas e inferencia estadística mediante intervalos de confianza t-Student— se evalúa si la capacidad instalada actual es adecuada ante una demanda heterogénea conformada por cuatro perfiles de usuario.

Los resultados demuestran que **la configuración actual es operacionalmente deficiente**, registrando un tiempo medio de espera en fila de **$15.65\text{ minutos}$** y exponiendo al **$61.2\%$** de los usuarios a esperas superiores a 5 minutos. Como solución óptima se modela y valida una transición hacia un sistema multicaja **$M/M/4$ con fila única (serpentín)**, la cual reduce la espera promedio a **$0.72\text{ minutos}$** y el riesgo de cola excesiva al **$4.0\%$**, garantizando equidad en el servicio y robustez ante usuarios de interacción lenta.

---

## Contenido

1. [Formulación Matemática y Parámetros del Sistema](#1-formulación-matemática-y-parámetros-del-sistema)
2. [Arquitectura del Simulador y Análisis de Código](#2-arquitectura-del-simulador-y-análisis-de-código)
3. [Metodología Experimental](#3-metodología-experimental)
4. [Análisis Detallado de Resultados y Gráficas](#4-análisis-detallado-de-resultados-y-gráficas)
   - [Figura 1: Determinación del Régimen Estable (Método de Welch)](#figura-1-determinación-del-régimen-estable-método-de-welch)
   - [Figura 2: Convergencia Asintótica y Cálculo de Réplicas](#figura-2-convergencia-asintótica-y-cálculo-de-réplicas)
   - [Figura 3: Diagnóstico Comparativo por Cajero (Punto 1 y ANOVA)](#figura-3-diagnóstico-comparativo-por-cajero-punto-1-y-anova)
   - [Figura 4: Caracterización Demográfica y Tiempos por Perfil (Punto 2)](#figura-4-caracterización-demográfica-y-tiempos-por-perfil-punto-2)
   - [Figura 5: Impacto de la Remoción del Sesgo Transitorio (Punto 5)](#figura-5-impacto-de-la-remoción-del-sesgo-transitorio-punto-5)
   - [Figura 6: Evaluación de Alternativas de Ingeniería y Toma de Decisiones (Punto 3)](#figura-6-evaluación-de-alternativas-de-ingeniería-y-toma-de-decisiones-punto-3)
   - [Figura 7: Marco Metodológico de Verificación, Calibración y Validación](#figura-7-marco-metodológico-de-verificación-calibración-y-validación)
   - [Figura 8: Validación Teórica Analítica y Comportamiento en Saturación](#figura-8-validación-teórica-analítica-y-comportamiento-en-saturación)
5. [Criterios de Decisión y Recomendaciones Operativas](#5-criterios-de-decisión-y-recomendaciones-operativas)
6. [Instrucciones de Despliegue y Reproducibilidad](#6-instrucciones-de-despliegue-y-reproducibilidad)
7. [Ficha Técnica y Créditos](#7-ficha-técnica-y-créditos)

---

## 1. Formulación Matemática y Parámetros del Sistema

Cada punto de salida cuenta con $c = 3$ cajeros automáticos independientes. Se asume que el proceso de interacción del usuario y la llegada de vehículos responden a variables aleatorias continuas de distribución exponencial negativa.

### 1.1 Perfiles Demográficos de Interacción

La población vehicular se segmenta en cuatro perfiles de usuario discretos ($k \in \{0, 1, 2, 3\}$):

| Perfil ($k$) | Proporción ($p_k$) | Tiempo Medio de Servicio ($1/\mu_k$) | Tasa de Servicio ($\mu_k$) | Tiempo Medio entre Arribos ($1/\lambda_k$) | Tasa de Llegada ($\lambda_k$) | Intensidad de Tráfico Individual ($\rho_k = \lambda_k/\mu_k$) |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Rápido** | $0.250$ ($25.0\%$) | $1.0\text{ min}$ | $1.000\text{ usu/min}$ | $3.0\text{ min}$ | $0.333\text{ usu/min}$ | $0.333$ |
| **Normal** | $0.200$ ($20.0\%$) | $3.0\text{ min}$ | $0.333\text{ usu/min}$ | $3.0\text{ min}$ | $0.333\text{ usu/min}$ | $1.000$ (Saturación) |
| **Lento** | $0.275$ ($27.5\%$) | $4.0\text{ min}$ | $0.250\text{ usu/min}$ | $5.0\text{ min}$ | $0.200\text{ usu/min}$ | $0.800$ |
| **Muy Lento** | $0.275$ ($27.5\%$) | $6.0\text{ min}$ | $0.167\text{ usu/min}$ | $7.0\text{ min}$ | $0.143\text{ usu/min}$ | $0.857$ |

*Nota metodológica:* La especificación del problema asigna un $25\%$ a usuarios rápidos, un $20\%$ a usuarios normales y declara que el porcentaje remanente ($55\%$) corresponde a usuarios lentos o muy lentos. Por principio de parsimonia y máxima entropía, dicho remanente se distribuye equitativamente ($27.5\%$ y $27.5\%$).

### 1.2 Parámetros Globales Consolidados

Considerando la mezcla probabilística ponderada por cajero:

- **Media ponderada entre arribos:**  
  $$E[A] = \sum_{k=0}^3 p_k E[A_k] = (0.25)(3) + (0.20)(3) + (0.275)(5) + (0.275)(7) = 4.650\text{ min}$$
- **Media ponderada de servicio:**  
  $$E[S] = \sum_{k=0}^3 p_k E[S_k] = (0.25)(1) + (0.20)(3) + (0.275)(4) + (0.275)(6) = 3.600\text{ min}$$
- **Factor de utilización teórico por cajero:**  
  $$\rho = \frac{E[S]}{E[A]} = \frac{3.600}{4.650} \approx 0.7742 \quad (77.42\%)$$
- **Tasa total de demanda que arriba a la salida:**  
  $$\Lambda_{\text{total}} = \frac{c}{E[A]} = \frac{3}{4.650} \approx 0.6452\text{ llegadas/min} \quad (\approx 38.71\text{ vehículos/hora})$$

---

## 2. Arquitectura del Simulador y Análisis de Código

El núcleo de simulación implementado en [`Laboratorio_Parqueaderos_Colab.ipynb`](Laboratorio_Parqueaderos_Colab.ipynb) y [`run_simulation.py`](run_simulation.py) está optimizado para cómputo vectorial masivo, eliminando cuellos de botella en la ejecución estocástica.

```text
[Módulo de Entrada]
  ├── generador(R, N, rng)       --> Muestreo matricial de perfiles y variables exponenciales
  │
[Motores de Tránsito y Espera]
  ├── lindley(A, S)              --> Evaluación vectorizada O(N) para régimen mononodo FIFO
  ├── simular_eventos(A, S)      --> Lista de eventos futuros (FEL) con montículo binario (heapq)
  └── fila_unica(A, S, c)        --> Despacho multicanal centralizado M/M/c
  │
[Módulos Estadísticos y de Decisión]
  ├── eliminar_transitorio(...)  --> Suavizamiento de Welch y detección del corte d
  ├── correr_bloque(...)         --> Algoritmo iterativo de precisión t-Student
  └── simular_grupo(...)         --> Balanceo de flujos para evaluación de escenarios
```

### 2.1 Generación Pseudoaleatoria Vectorizada (`generar`)
Genera tensores de arribos $A \in \mathbb{R}^{R \times N}$ y servicios $S \in \mathbb{R}^{R \times N}$ condicionados al perfil del usuario muestreado:
```python
def generar(R, N, rng, k=1.0, probs=PROB, llegada="tipo"):
    tipo = rng.choice(4, size=(R, N), p=probs)
    if llegada == "tipo":
        A = rng.exponential(LLEG[tipo] * k)
    else:
        A = rng.exponential(MEDIA_LLEG * k, size=(R, N))
    S = rng.exponential(SERV[tipo])
    return tipo, A, S
```
La indexación directa mediante arreglos contiguos en C (`numpy`) permite simular $1.8 \times 10^7$ arribos en fracciones de segundo bajo la semilla maestra reproducible `SEMILLA = 2026`.

### 2.2 Recursión Integral de Lindley (`lindley`)
Para una cola $G/G/1$ con orden de atención FIFO, el retardo en cola $W_{q,i}$ del usuario $i$ se define rigurosamente mediante la ecuación integral de Lindley:
$$W_{q,i} = \max\left(0,\, W_{q,i-1} + S_{i-1} - A_i\right), \quad \text{con } W_{q,0} = 0$$
Esta ecuación se computa paralelizando todas las réplicas $R$ sobre el eje 0:
```python
def lindley(A, S):
    Wq = np.zeros_like(S)
    for i in range(1, S.shape[1]):
        Wq[:, i] = np.maximum(0.0, Wq[:, i-1] + S[:, i-1] - A[:, i])
    return Wq
```

### 2.3 Simulador Formal de Eventos Discretos (`simular_eventos`)
Para propósitos de **verificación de caja blanca**, se diseñó un motor de eventos discretos con un montículo (`heapq`) de eventos duales (arribo $= 1$, salida $= 0$). Esto permite corroborar la consistencia lógica de la formulación matricial frente al modelo clásico de eventos orientados en el tiempo.

### 2.4 Inferencia por Intervalos de Confianza t-Student (`ic_t`)
Determina el estimador insesgado de la media $\bar{X}$, el error estándar $SE$ y el semi-intervalo $ME$:
$$ME = t_{n-1,\, 1-\alpha/2} \cdot \frac{s}{\sqrt{n}}, \qquad ER\% = 100 \cdot \frac{ME}{\bar{X}}$$
Garantizando que la amplitud de incertidumbre sobre los estimadores respete los límites exigidos por la teoría muestral.

---

## 3. Metodología Experimental

El protocolo de experimentación se diseñó en dos etapas secuenciales para evitar el sesgo de datos dependientes:

1. **Etapa Piloto y Remoción del Transitorio:**  
   Se ejecutaron $R_{\text{piloto}} = 600$ réplicas de los 3 cajeros ($1800$ trayectorias) con longitud $N = 6000$ usuarios partiendo de un estado inicial vacío ($W_{q,0} = 0$). Sobre la serie temporal media transversal, se aplicó el algoritmo de Welch con ventana de filtrado $w = 200$. El punto de corte del transitorio se identificó en **$d = 149$ usuarios**.
2. **Dimensionamiento Muestral Definitivo:**  
   Con un bloque base de $n_0 = 10$ réplicas, se estimó la varianza residual en régimen permanente. La proyección asintótica determinó la necesidad de **$R = 43$ réplicas** para garantizar un error relativo $\le 5\%$ con un nivel de confianza del $95\%$. El error máximo observado en los cajeros fue de **$3.74\%$**.

---

## 4. Análisis Detallado de Resultados y Gráficas

A continuación se detalla el fundamento cuantitativo de cada una de las figuras producidas por la simulación y almacenadas en el directorio [`fig/`](fig).

---

### Figura 1: Determinación del Régimen Estable (Método de Welch)
*Archivo:* [`fig/f1_estado_estable.png`](fig/f1_estado_estable.png) — *Ejecución:* Celda 5 del cuaderno.

![Figura 1 - Estado Estable](fig/f1_estado_estable.png)

#### Fundamento y Procedimiento de Construcción:
- **Panel (a) — Trayectorias Estocásticas Individuales:** Exhibe la dispersión intrínseca de 5 réplicas individuales. Refleja la alta varianza del tiempo en el sistema $W$ debido a la presencia combinada de usuarios lentos y muy lentos.
- **Panel (b) — Media Ensamble y Filtrado de Welch:** Representa la media transversal $\bar{W}(i) = \frac{1}{R}\sum_{r=1}^R W_{r,i}$ calculada a través de las 1800 secuencias piloto. Se superpone la media móvil con ventana $w = 200$. La asíntota del régimen permanente converge en $W_{\text{estable}} \approx 19.09\text{ min}$. La franja sombreada delimita la banda de tolerancia de $\pm 5\%$ ($[18.14, 20.04]\text{ min}$). El corte definitivo se alcanza en $d = 149$ usuarios (línea vertical discontinua roja), punto a partir del cual el promedio jamás abandona la banda.
- **Panel (c) — Promedio Acumulado Temporal:** Muestra cómo el acumulador temporal continuo tarda miles de usuarios en diluir la inercia del estado inicial en vacío, demostrando por qué no debe promediarse la serie completa sin corte transitorio previo.
- **Panel (d) — Comparativa Homogénea entre Cajeros:** Corrobora que la tasa de estabilización es estructuralmente idéntica en los tres cajeros de la salida.

---

### Figura 2: Convergencia Asintótica y Cálculo de Réplicas
*Archivo:* [`fig/f2_replicas.png`](fig/f2_replicas.png) — *Ejecución:* Celda 6 del cuaderno.

![Figura 2 - Réplicas e Intervalos de Confianza](fig/f2_replicas.png)

#### Fundamento y Procedimiento de Construcción:
- **Panel Izquierdo — Error Relativo vs. Réplicas:** Evalúa la precisión estadística del estimador $\bar{Y} = \frac{1}{N-d}\sum_{i=d}^N W_i$. Con $n=10$ réplicas el error relativo alcanzaba el $10.25\%$, superando el umbral admisible. Al escalar iterativamente a $R=43$ réplicas, el error relativo decae monótonamente hasta el $3.37\%$, $3.74\%$ y $3.49\%$ en los cajeros 1, 2 y 3 respectivamente, garantizando una estimación robusta.
- **Panel Derecho — Estabilización del Intervalo de Confianza:** Ilustra la convergencia de la media muestral global y la reducción del ancho del intervalo de confianza al $95\%$ a medida que se acumulan réplicas, centrada en el valor asintótico teórico.

---

### Figura 3: Diagnóstico Comparativo por Cajero (Punto 1 y ANOVA)
*Archivo:* [`fig/f3_cajeros.png`](fig/f3_cajeros.png) — *Ejecución:* Celda 8 del cuaderno.

![Figura 3 - Desempeño por Cajero](fig/f3_cajeros.png)

#### Estadísticas Consolidadas (Régimen Estable, $R = 43$ réplicas):
| Identificador | Tiempo Total $W$ (min) | IC $95\%$ $W$ (min) | Tiempo en Fila $W_q$ (min) | Tiempo de Uso $S$ (min) | Utilización $\rho$ |
|:---|:---:|:---:|:---:|:---:|:---:|
| **Cajero 1** | **$18.474$** | $[17.851,\, 19.096]$ | $14.885$ | $3.589$ | $77.3\%$ |
| **Cajero 2** | **$19.349$** | $[18.625,\, 20.072]$ | $15.734$ | $3.614$ | $77.4\%$ |
| **Cajero 3** | **$19.367$** | $[18.691,\, 20.042]$ | $15.767$ | $3.600$ | $77.4\%$ |

#### Análisis e Interpretación:
- **Menor tiempo promedio de atención:** **Cajero 1** ($18.474\text{ min}$).
- **Mayor tiempo promedio de atención:** **Cajero 3** ($19.367\text{ min}$).
- **Prueba de Hipótesis (ANOVA Unifactorial):**
  $$H_0: \mu_{W,1} = \mu_{W,2} = \mu_{W,3} \quad \text{vs.} \quad H_1: \exists \, j \neq k \mid \mu_{W,j} \neq \mu_{W,k}$$
  Estadístico $F = 2.330$, $p\text{-valor} = 0.1015$.  
  Dado que $p > 0.05$, **no se rechaza la hipótesis nula**. No existe evidencia estadística de asimetría operativa entre cajeros; la brecha observada ($0.89\text{ min}$) responde exclusivamente a la varianza residual del muestreo pseudoaleatorio.

---

### Figura 4: Caracterización Demográfica y Tiempos por Perfil (Punto 2)
*Archivo:* [`fig/f4_tipos.png`](fig/f4_tipos.png) — *Ejecución:* Celda 10 del cuaderno.

![Figura 4 - Análisis por Perfil de Usuario](fig/f4_tipos.png)

#### Estadísticas por Tipo de Usuario:
| Perfil | Proporción Observada | Proporción Teórica | Usuarios / Réplica | Tasa Salida Total | Espera en Fila $W_q$ | Tiempo Total $W$ |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Rápido** | $25.002\%$ | $25.000\%$ | $4388.56$ | $9.66\text{ usu/h}$ | $16.518\text{ min}$ | $17.518\text{ min}$ |
| **Normal** | $19.989\%$ | $20.000\%$ | $3508.61$ | $7.73\text{ usu/h}$ | $16.575\text{ min}$ | $19.587\text{ min}$ |
| **Lento** | $27.504\%$ | $27.500\%$ | $4827.86$ | $10.63\text{ usu/h}$ | $15.139\text{ min}$ | $19.136\text{ min}$ |
| **Muy Lento** | $27.505\%$ | $27.500\%$ | $4827.98$ | $10.63\text{ usu/h}$ | $14.016\text{ min}$ | $20.014\text{ min}$ |

#### Bondad de Ajuste y Diagnóstico:
- **Test de Chi-cuadrado ($\chi^2$):** $\chi^2 = 0.062$, $p\text{-valor} = 0.9959$. Confirma perfecta calibración estocástica.
- **Efecto de Bloqueo Cruzado:** Se revela que los usuarios rápidos sufren una espera en cola prácticamente igual o mayor que los usuarios lentos ($16.52\text{ min}$ vs. $14.02\text{ min}$). En colas mononodo independientes, un usuario rápido que llega detrás de uno lento queda indefenso ante la lentitud ajena, generando una profunda inequidad en el servicio.

---

### Figura 5: Impacto de la Remoción del Sesgo Transitorio (Punto 5)
*Archivo:* [`fig/f8_transitorio.png`](fig/f8_transitorio.png) — *Ejecución:* Celda 12 del cuaderno.

![Figura 5 - Análisis del Transitorio](fig/f8_transitorio.png)

#### Cuantificación del Sesgo de Inicialización:
- **Estimación con transitorio ($i \ge 0$):** $\bar{W}_{\text{con}} = 18.988\text{ min}$ (IC $95\%$: $[18.606, 19.370]$).
- **Estimación sin transitorio ($i \ge 149$):** $\bar{W}_{\text{sin}} = 19.063\text{ min}$ (IC $95\%$: $[18.684, 19.442]$).
- **Magnitud del sesgo:** $-0.396\%$.

#### Desglose de los Paneles:
- **(a) Evolución Temporal:** Contrasta la región inicial suprimida (sombreado gris) frente al tramo asintótico conservado.
- **(b) Estimación de Densidad Kernel (KDE):** Evidencia el corrimiento hacia la derecha de la distribución de tiempos tras eliminar las observaciones iniciales de baja congestión.
- **(c) Gráfico de Dispersión Réplica a Réplica:** Todas las realizaciones se alinean por encima de la diagonal $y=x$, certificando que el cálculo con transitorio subestima de manera determinística la congestión real del sistema.
- **(d) Intervalos de Confianza por Cajero:** Muestra visualmente la brecha entre el estimador sesgado y el no sesgado.

---

### Figura 6: Evaluación de Alternativas de Ingeniería y Toma de Decisiones (Punto 3)
*Archivo:* [`fig/f5_escenarios.png`](fig/f5_escenarios.png) — *Ejecución:* Celda 14 del cuaderno.

![Figura 6 - Comparativa de Escenarios](fig/f5_escenarios.png)

#### Matriz de Comparación Operativa:
| Escenario Evaluado | Cajeros | Esquema de Filas | Utilización $\rho_{\text{máx}}$ | Espera en Fila $W_q$ (min) | Límite Sup. IC $95\%$ $W_q$ | Probabilidad $P(W_q > 5\text{ min})$ | Cola Media $L_q$ (vehículos) | Dictamen Técnico |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **A. Estado Actual** | $3$ | Independientes | $77.5\%$ | $15.65$ | $16.03$ | **$61.2\%$** | $3.37$ | **RECHAZADO** |
| **B. Expansión 4 Cajeros** | $4$ | Independientes | $58.2\%$ | $6.51$ | $6.60$ | **$37.5\%$** | $1.05$ | **RECHAZADO** |
| **C. Expansión 5 Cajeros** | $5$ | Independientes | $46.5\%$ | $4.11$ | $4.14$ | **$26.5\%$** | $0.53$ | **RECHAZADO** |
| **D. Fila Única 3 Cajeros** | $3$ | Fila Única | $77.5\%$ | $4.06$ | $4.27$ | **$28.4\%$** | $2.62$ | **RECHAZADO** |
| **E. Fila Única 4 Cajeros** | **$4$** | **Fila Única** | **$58.2\%$** | **$0.72$** | **$0.75$** | **$4.0\%$** | **$0.46$** | **SELECCIONADO** |
| **F. Especializado** | $4$ | 1 Rápido + 3 Lentos | $59.2\%$ | $5.49$ | $5.55$ | **$31.6\%$** | $0.92$ | **RECHAZADO** |

*Interpretación de la Gráfica:* En verde se destaca la única alternativa que satisface simultáneamente los 4 umbrales de ingeniería fijados. Se comprueba que **la unificación de la fila produce sinergia de pooling**, eliminando tiempos muertos de servidores mientras otros están saturados.

---

### Figura 7: Marco Metodológico de Verificación, Calibración y Validación
*Archivo:* [`fig/f6_vv_flujo.png`](fig/f6_vv_flujo.png) — *Ejecución:* Celda 16 del cuaderno.

![Figura 7 - Flujo V&V](fig/f6_vv_flujo.png)

Diagrama de bloques estandarizado conforme a las directrices de Sargent y Balci, estructurando:
1. **Verificación Computacional:** Coincidencia exacta entre el simulador por eventos y la recursión matricial de Lindley ($|\Delta| < 10^{-11}$).
2. **Calibración Paramétrica:** Errores de calibración en medias y proporciones inferiores al $0.6\%$ con respecto al enunciado del problema.
3. **Validación Conceptual:** Contraste contra modelos teóricos cerrados.

---

### Figura 8: Validación Teórica Analítica y Comportamiento en Saturación
*Archivo:* [`fig/f7_validacion.png`](fig/f7_validacion.png) — *Ejecución:* Celda 16 del cuaderno.

![Figura 8 - Validación Teórica](fig/f7_validacion.png)

#### Pruebas de Validación Ejecutadas:
1. **Contrastes Analíticos $M/M/1$ Puros:**  
   Se evaluaron cohortes homogéneas individuales frente a la fórmula teórica $W = \frac{1}{\mu - \lambda}$:
   - *Rápido ($\rho = 0.333$):* Teórico $1.500\text{ min}$ vs. Simulado **$1.502\text{ min}$** (IC: $[1.498, 1.506]$, $p = 0.442$).
   - *Lento ($\rho = 0.800$):* Teórico $20.000\text{ min}$ vs. Simulado **$20.010\text{ min}$** (IC: $[19.769, 20.251]$, $p = 0.933$).
   - *Muy Lento ($\rho = 0.857$):* Teórico $42.000\text{ min}$ vs. Simulado **$42.126\text{ min}$** (IC: $[41.185, 43.067]$, $p = 0.788$).
2. **Validación de Mezcla mediante Ecuación de Pollaczek-Khinchine ($M/G/1$):**  
   Bajo flujo de llegadas Poisson consolidadas, el valor analítico exacto es $W_{\text{PK}} = 19.17\text{ min}$. El valor simulado obtenido fue **$19.13\text{ min}$** (IC $95\%$: $[18.95, 19.31]$, $p = 0.627$).
3. **Aproximación de Kingman para Redes $G/G/1$ Generales:**  
   $W_{q,\text{Kingman}} \approx 17.16\text{ min}$, coherente con el orden de magnitud simulado ($15.46\text{ min}$).
4. **Respuesta en Régimen Crítico ($\rho = 1.0$):**  
   Para usuarios normales con $\lambda = \mu = 1/3$, no existe régimen estacionario. El panel derecho demuestra que la longitud de cola diverge siguiendo asintóticamente la difusión Browniana proporcional a $\sqrt{n}$.

---

## 5. Criterios de Decisión y Recomendaciones Operativas

### 5.1 Criterios de Aceptación del Nivel de Servicio
Para que una configuración sea catalogada como viable, debe satisfacer con el límite superior de su intervalo de confianza ($95\%$):
1. **Tiempo medio de espera en cola:** $W_q \le 5.0\text{ minutos}$.
2. **Probabilidad de espera crítica:** $P(W_q > 5\text{ minutos}) \le 20.0\%$.
3. **Tasa de utilización del equipamiento:** $\rho \le 90.0\%$ (reserva de capacidad ante contingencias).
4. **Longitud promedio de la fila vehicular:** $L_q \le 5.0\text{ vehículos/cola}$.

### 5.2 Veredicto Operativo
- **¿Es suficiente con tres cajeros automáticos en la salida?**  
  **NO.** El sistema actual viola categóricamente los criterios de nivel de servicio: un tiempo medio de espera de $15.65\text{ minutos}$ y más del $61\%$ de los conductores esperando por encima de 5 minutos generan congestión severa, emisiones contaminantes concentradas y degradación de la experiencia del cliente.
- **Estrategia Seleccionada:**  
  Se dictamina la **adopción de la Alternativa E (4 cajeros automáticos con Fila Única centralizada)**.  
  - La espera media se desploma a **$43\text{ segundos}$ ($0.72\text{ minutos}$)** (reducción del $95.4\%$).
  - La probabilidad de exceder 5 minutos cae a un marginal **$4.0\%$**.
  - La utilización del $58.2\%$ protege los cajeros contra el desgaste acelerado y amortigua picos estacionales de demanda.

---

## 6. Instrucciones de Despliegue y Reproducibilidad

### Opción 1: Ejecución en la Nube (Google Colab)
1. Cargue el archivo [`Laboratorio_Parqueaderos_Colab.ipynb`](Laboratorio_Parqueaderos_Colab.ipynb) en su entorno de Google Drive o Colab.
2. Seleccione en el menú superior: `Entorno de ejecución` $\rightarrow$ `Ejecutar todas`.
3. El script ejecuta las $1800$ secuencias piloto, los algoritmos iterativos y la validación formal en aproximadamente $40\text{ segundos}$, exportando las figuras a `fig/`.

### Opción 2: Ejecución Local en Terminal
Requiere Python 3.9 o superior.

```bash
# 1. Clonar o posicionarse en el directorio del proyecto
cd "d:/IU Digital/simulacion/tarea 4/final"

# 2. Instalar dependencias científicas
pip install numpy scipy pandas matplotlib

# 3. Ejecutar el pipeline completo de simulación
python run_simulation.py
```

Al concluir la ejecución, el script imprimirá en consola las tablas ANOVA, el resumen de bondad de ajuste $\chi^2$, los contrastes de hipótesis y actualizará los archivos gráficos en [`fig/`](fig).

---

## 7. Ficha Técnica y Créditos

- **Institución:**  — IU Digital de Antioquia
- **Facultad:** Ingeniería y Ciencias Computacionales
- **Programa Académico:** Ingeniería de Software / Sistemas
- **Asignatura:** Simulación de Sistemas
- **Docente:** Dr. Julián Andrés Loaiza López
- **Semestre Académico:** 2026-II

### Equipo Investigador (Grupo de Trabajo 5)
- **Sebastian Garces Cadavid**
- **Sofia Miranda Cubides**
- **Oscar Rene Peñaloza Ardila**
- **Andres Mauricio Quintero Rios**
