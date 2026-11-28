# Simulación del Sistema de Pago de Parqueaderos
### Centro Comercial Supercentro — Análisis de Capacidad y Optimización de Filas

Este repositorio contiene el modelo de simulación estocástica desarrollado en Python (Google Colab) para analizar y optimizar el sistema de pago de estacionamiento del centro comercial **Supercentro**.

---

## 1. El Problema a Resolver

En los puntos de salida de Supercentro, los usuarios pagan el parqueadero en cajeros automáticos donde digitan la placa de su vehículo y pagan. Actualmente existen **3 cajeros automáticos en cada punto de salida**:
- Cada cajero tiene su **propia fila independiente** (disciplina FIFO: primero en llegar, primero en ser atendido).
- Los clientes **no cambian de fila ni abandonan** una vez entran.
- Cada cajero funciona de manera autónoma como un modelo de colas **$M/M/1$**.

### La Pregunta Central
> **¿Es suficiente con tres cajeros en cada salida, o se deben instalar más cajeros para atender la demanda y el tiempo que demoran los usuarios más lentos?**

A través de la simulación en Google Colab reproducimos el comportamiento de miles de usuarios en condiciones reales, evaluamos la congestión y demostramos cuál es la mejor estrategia de mejora.

---

##  2. Tipos de Usuarios y Parámetros

La velocidad con la que los usuarios interactúan con la pantalla del cajero varía según su experiencia:

| Tipo de Usuario | % del Total | Tiempo usando el cajero (Servicio) | Tiempo entre llegadas | Impacto en el Sistema |
|:---|:---:|:---:|:---:|:---|
| **Rápido** | **25.0%** | **1 minuto** | Cada 3 minutos | Paga de forma ágil y casi inmediata. |
| **Normal** | **20.0%** | **3 minutos** | Cada 3 minutos | Tiempo de atención promedio. |
| **Lento** | **27.5%** | **4 minutos** | Cada 5 minutos | Se toma su tiempo para digitar y pagar. |
| **Muy lento** | **27.5%** | **6 minutos** | Cada 7 minutos | Presenta dudas o dificultades frente al cajero. |

> **Observación clave:** El **55% de los clientes** son lentos o muy lentos. Cuando un cliente rápido queda detrás de un cliente lento en una fila independiente, queda atrapado esperando varios minutos, aunque su propio pago solo tarde 60 segundos.

---

##  3. Estructura y Funcionamiento del Código

Todo el código se encuentra centralizado en el cuaderno [`Laboratorio_Parqueaderos_Colab.ipynb`](Laboratorio_Parqueaderos_Colab.ipynb), estructurado en módulos claros:

1. **Generación de usuarios (`generar`):**  
   Crea miles de clientes virtuales asignando a cada uno su tipo de usuario (respetando los porcentajes 25%, 20%, 27.5% y 27.5%) y calculando sus tiempos de llegada y de atención mediante distribuciones exponenciales.

2. **Cálculo de tiempos en fila (`lindley`):**  
   Utiliza la ecuación recursiva de Lindley:  
   $$W_{q, i} = \max(0, W_{q, i-1} + S_{i-1} - A_i)$$  
   Permite calcular en milésimas de segundo el tiempo exacto que cada persona espera en la fila a partir del cliente que tenía adelante.

3. **Eliminación del arranque en frío (`eliminar_transitorio`):**  
   Al iniciar la jornada, los cajeros están vacíos y no hay congestión. El código detecta cuándo el sistema alcanza su nivel de fila habitual y descarta los primeros usuarios para medir la hora pico real.

4. **Confiabilidad estadística (`correr_bloque` e `ic_t`):**  
   Para que los resultados no dependan de un golpe de suerte o azar, la simulación se ejecuta de manera automatizada durante **43 réplicas completas**, calculando promedios con un nivel de confianza del **95%** e intervalos t-Student con un margen de error menor al **5%**.

---

## 4. Explicación de las Gráficas (Paso a Paso)

Las gráficas generadas por el cuaderno se almacenan en la carpeta [`fig/`](fig). Cada una responde a los puntos solicitados en la actividad:

---

### Gráfica 1: Determinación del Estado Estable
**Archivo:** [`fig/f1_estado_estable.png`](fig/f1_estado_estable.png)

![Gráfica 1 - Estado Estable](fig/f1_estado_estable.png)

- **¿Qué muestra?**  
  Muestra cómo el tiempo que pasa un cliente en el sistema va aumentando desde que el cajero arranca en cero hasta que la fila se estabiliza alrededor de los 19 minutos.
- **¿Cómo se calculó en el código?**  
  Se ejecutó un piloto de 600 réplicas (1,800 secuencias de 6,000 usuarios). Se promedió la espera del usuario en cada posición $i$ a través de todas las réplicas (método de Welch) y se aplicó una media móvil de 200 usuarios con una banda de tolerancia del $\pm 5\%$.
- **Conclusión práctica:**  
  La fila se estabiliza a partir del usuario **$d = 149$**. Los primeros 149 usuarios corresponden al calentamiento inicial del sistema y deben excluirse para no sesgar los cálculos de horas pico.

---

### Gráfica 2: Número de Réplicas Necesarias
**Archivo:** [`fig/f2_replicas.png`](fig/f2_replicas.png)

![Gráfica 2 - Número de Réplicas](fig/f2_replicas.png)

- **¿Qué muestra?**  
  Muestra cómo disminuye el error de estimación a medida que agregamos más repeticiones a la simulación.
- **¿Cómo se calculó en el código?**  
  Se evaluó un bloque inicial de 10 réplicas donde el error relativo era del $10.25\%$. Mediante la fórmula estadística iterativa de t-Student, se proyectó el número de corridas necesarias para reducir el error por debajo del $5\%$.
- **Conclusión práctica:**  
  Con **43 réplicas**, el margen de error máximo se reduce al **3.74%**, asegurando que los resultados son precisos y estadísticamente representativos.

---

### Gráfica 3: Comparación entre Cajeros (Punto 1)
**Archivo:** [`fig/f3_cajeros.png`](fig/f3_cajeros.png)

![Gráfica 3 - Comparativa Cajeros](fig/f3_cajeros.png)

- **¿Qué muestra?**  
  Compara el tiempo promedio en el sistema de los clientes en cada uno de los tres cajeros.
- **¿Cómo se calculó en el código?**  
  Se promediaron las 43 réplicas en régimen estable:
  - **Cajero 1:** **18.47 minutos** (menor tiempo promedio).
  - **Cajero 2:** **19.35 minutos**.
  - **Cajero 3:** **19.37 minutos** (mayor tiempo promedio).
  Se aplicó un análisis de varianza (ANOVA unifactorial) obteniendo $F = 2.33$ y un $p\text{-valor} = 0.1015$.
- **Conclusión práctica:**  
  Dado que el valor $p > 0.05$, se concluye que **no hay diferencia real entre cajeros**. La pequeña diferencia de segundos entre el Cajero 1 y el Cajero 3 es fruto de la aleatoriedad natural del sistema.

---

### Gráfica 4: Mezcla de Usuarios y Tiempos por Tipo (Punto 2)
**Archivo:** [`fig/f4_tipos.png`](fig/f4_tipos.png)

![Gráfica 4 - Usuarios por Tipo](fig/f4_tipos.png)

- **¿Qué muestra?**  
  Compara las proporciones de usuarios atendidos frente a los valores esperados y muestra el tiempo de espera segregado por perfil.
- **¿Cómo se calculó en el código?**  
  Se contabilizaron más de 754,000 usuarios en las réplicas (25.0% rápidos, 20.0% normales, 27.5% lentos y 27.5% muy lentos). Una prueba de bondad de ajuste Chi-cuadrado arrojó $\chi^2 = 0.062$ ($p = 0.9959$), validando la fidelidad de los datos.
- **Conclusión práctica:**  
  La gráfica evidencia el **bloqueo mutuo**: un usuario rápido espera en la fila casi lo mismo que uno lento (~16 minutos), porque en filas independientes queda retenido detrás de usuarios lentos.

---

### Gráfica 5: Eliminación del Estado Transitorio: Antes vs. Después (Punto 5)
**Archivo:** [`fig/f8_transitorio.png`](fig/f8_transitorio.png)

![Gráfica 5 - Eliminación del Transitorio](fig/f8_transitorio.png)

- **¿Qué muestra?**  
  Contrasta los resultados si calculamos el promedio con todos los usuarios (arranque en frío incluido) frente al cálculo eliminando el calentamiento inicial.
- **¿Cómo se calculó en el código?**  
  Se comparó el promedio global con transitorio (**18.988 min**) vs. sin transitorio (**19.063 min**), detectando un sesgo de subestimación del $-0.396\%$.
- **Conclusión práctica:**  
  Incluir el arranque matutino distorsiona la realidad, haciendo creer que la espera es menor. Eliminar el transitorio garantiza que las decisiones se tomen con las cifras reales de congestión.

---

### Gráfica 6: Evaluación de Alternativas de Mejora (Punto 3)
**Archivo:** [`fig/f5_escenarios.png`](fig/f5_escenarios.png)

![Gráfica 6 - Escenarios de Mejora](fig/f5_escenarios.png)

- **¿Qué muestra?**  
  Compara 6 alternativas frente a los criterios del grupo de trabajo:
  1. Espera media en fila $\le 5\text{ minutos}$.
  2. Probabilidad de esperar más de 5 minutos $\le 20\%$.
  3. Utilización del cajero $\le 90\%$.
- **Resultados de las alternativas:**
  - **A. Situación actual (3 cajeros independientes):** Espera media de **15.65 minutos** y **61.2%** de clientes esperando más de 5 minutos.  **No cumple**.
  - **B. 4 cajeros independientes:** Espera de 6.51 minutos y 37.5% de clientes esperando más de 5 minutos.  **No cumple**.
  - **E. 4 cajeros con Fila Única (Serpentín):** Espera media de **0.72 minutos (43 segundos)** y solo el **4.0%** esperando más de 5 minutos.  **Cumple todos los criterios**.

---

### Gráficas 7 y 8: Verificación, Calibración y Validación (Punto 4)
**Archivos:** [`fig/f6_vv_flujo.png`](fig/f6_vv_flujo.png) y [`fig/f7_validacion.png`](fig/f7_validacion.png)

![Gráfica 7 - Flujo V&V](fig/f6_vv_flujo.png)
![Gráfica 8 - Validación Teórica](fig/f7_validacion.png)

- **¿Qué representan?**
  - **Verificación:** Se comparó el simulador de eventos discretos con la fórmula de Lindley obteniendo una diferencia prácticamente nula ($10^{-11}$), demostrando que no existen errores lógicos en el software.
  - **Calibración:** Los promedios generados reprodujeron los datos del centro comercial con desviaciones menores al 0.5%.
  - **Validación teórica:** Se contrastaron submodelos homogéneos contra las fórmulas analíticas de colas $M/M/1$, la ecuación de Pollaczek-Khinchine ($M/G/1$) y el comportamiento en saturación crítica ($\rho = 1.0$), donde la cola crece proporcional a $\sqrt{n}$.

---

## 5. Decisión y Recomendación para el Centro Comercial

### ¿Son suficientes 3 cajeros?
> **RESPUESTA: NO.**  
> Mantener 3 cajeros con filas independientes genera tiempos de espera inaceptables (**15.65 minutos en fila**) y expone al **61.2% de los visitantes** a demoras excesivas, deteriorando la experiencia del cliente en el centro comercial.

### Estrategia Recomendada
Implementar la **Alternativa E**:
1. **Instalar 1 cajero adicional** en cada punto de salida (pasando de 3 a 4 cajeros).
2. **Implementar una Fila Única centralizada (sistema serpentín):**
   - Todos los clientes forman una sola fila.
   - El primer usuario de la fila se dirige inmediatamente al primer cajero que quede libre.

### Ventajas de esta solución:
- **Reducción del 95.4% en el tiempo de espera:** La espera promedio cae de 15.65 minutos a solo **43 segundos**.
- **Equidad en el servicio:** Si un usuario tarda 6 minutos en un cajero, los usuarios siguientes continúan pasando por los otros 3 cajeros libres sin sufrir demoras injustas.
- **Bajo costo operativo:** Solo se requiere demarcar la zona con cinta separadora y adquirir un cajero adicional.

---

## 6. ¿Cómo Ejecutar este Proyecto?

El proyecto está diseñado para ejecutarse de manera directa y reproducible en **Google Colab**:

1. Abre el cuaderno [`Laboratorio_Parqueaderos_Colab.ipynb`](Laboratorio_Parqueaderos_Colab.ipynb) en Google Colab.
2. En el menú superior, selecciona: **Entorno de ejecución > Ejecutar todas** (o presiona `Ctrl + F9`).
3. El código ejecutará las 600 réplicas del piloto, las 43 réplicas definitivas, las pruebas estadísticas y guardará todas las figuras en la carpeta `fig/` en aproximadamente **40 segundos**.

---

## Equipo de Trabajo
- **Sebastian Garces Cadavid**
- **Sofia Miranda Cubides**
- **Oscar Rene Peñaloza Ardila**
- **Andres Mauricio Quintero Rios**

*Simulación de Sistemas — IU Digital de Antioquia*
