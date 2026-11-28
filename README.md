# Simulación del Sistema de Pago de Parqueaderos
## Centro Comercial Supercentro — Análisis y Mejora del Servicio de Cajeros

---

## 📌 ¿De qué trata este proyecto?

En el Centro Comercial **Supercentro**, los clientes pagan el estacionamiento en cajeros automáticos antes de salir. En cada punto de salida hay actualmente **3 cajeros automáticos**. Cada cajero tiene su propia fila independiente y atiende a los clientes en orden de llegada (el primero que llega es el primero en pagar).

### El problema a resolver
La administración del centro comercial necesita saber:
> **¿Son suficientes 3 cajeros en cada salida, o se deben instalar más cajeros para atender la demanda y el tiempo que demoran los usuarios más lentos?**

Para responder con certeza y respaldo técnico, desarrollamos un **modelo de simulación en Python (Google Colab)** que reproduce el comportamiento de las filas, mide los tiempos de espera reales y evalúa diferentes soluciones para evitar congestiones.

---

## 👥 Datos y Tipos de Usuarios

El sistema atiende a 4 tipos de clientes según su destreza frente a la pantalla del cajero:

| Tipo de Usuario | % del Total | Tiempo que tarda usando el cajero | Tiempo promedio entre llegadas | Descripción |
|:---|:---:|:---:|:---:|:---|
| **Rápido** | 25% | **1 minuto** | Cada 3 minutos | Usuario ágil, conoce el sistema y paga de inmediato. |
| **Normal** | 20% | **3 minutos** | Cada 3 minutos | Usuario promedio, realiza el proceso con calma. |
| **Lento** | 27.5% | **4 minutos** | Cada 5 minutos | Usuario poco familiarizado con el sistema. |
| **Muy lento** | 27.5% | **6 minutos** | Cada 7 minutos | Usuario con dificultades o dudas frente a la pantalla. |

> **Dato clave:** Más de la mitad de los usuarios (**55%**) son lentos o muy lentos (tardan entre 4 y 6 minutos en el cajero). Esto genera que, si un usuario rápido queda atrapado detrás de uno lento en una fila individual, tenga que esperar mucho tiempo aunque su trámite solo tarde 1 minuto.

---

## ⚙️ ¿Cómo funciona el código de simulación?

El cuaderno [`Laboratorio_Parqueaderos_Colab.ipynb`](Laboratorio_Parqueaderos_Colab.ipynb) está organizado de forma lógica y sencilla:

1. **Generador de usuarios (`generar`):**  
   Crea miles de usuarios virtuales respetando los porcentajes exactos (25% rápidos, 20% normales, 27.5% lentos y 27.5% muy lentos) y les asigna su tiempo de llegada y su tiempo de atención usando distribuciones exponenciales.

2. **Cálculo de la fila (`lindley`):**  
   Aplica una regla matemática básica:  
   *Si cuando llego el cajero está libre, me atienden de inmediato.*  
   *Si el cajero está ocupado, mi tiempo de espera es igual al tiempo que le faltaba al cliente anterior menos el tiempo que tardé en llegar.*  
   Esta regla permite calcular la espera de miles de personas en segundos.

3. **Corte del calentamiento o estado transitorio (`eliminar_transitorio`):**  
   Al prender los cajeros en la mañana, el sistema arranca vacío y no hay filas. Ese período inicial no refleja la realidad de una hora pico. El código detecta cuándo la fila alcanza su nivel normal y descarta los primeros usuarios para no distorsionar las estadísticas.

4. **Cálculo de réplicas e intervalos de confianza (`ic_t` y `correr_bloque`):**  
   Una sola simulación puede tener buena o mala suerte por puro azar. Para que los resultados sean confiables, el código repite la simulación **43 veces** completas y calcula promedios con un 95% de confianza.

---

## 📊 ¿Cómo se llegó a cada gráfica y qué significan?

Todas las gráficas generadas por el código se guardan en la carpeta [`fig/`](fig). A continuación se explica cada una en palabras sencillas:

---

### Gráfica 1: ¿Cuándo se estabiliza la fila? (Estado Estable)
**Archivo:** [`fig/f1_estado_estable.png`](fig/f1_estado_estable.png)

![Gráfica 1 - Estado Estable](fig/f1_estado_estable.png)

- **¿Qué muestra?**  
  Muestra cómo va creciendo el tiempo de espera desde que el cajero abre sus puertas vacío (minuto 0) hasta que la fila se estabiliza en su ritmo normal de operación.
- **¿Cómo se calculó en el código?**  
  Se simularon 600 repeticiones con 6,000 usuarios cada una. Se promedió la espera de cada usuario a lo largo de todas las repeticiones y se trazó una línea suavizada (media móvil). Cuando esa línea entra y se queda dentro de una banda del 5% del valor final (alrededor de 19 minutos), se marca el punto de corte.
- **Conclusión práctica:**  
  Los primeros **149 usuarios** corresponden al período de "arranque" (estado transitorio). A partir del usuario 150, el sistema entra en su régimen normal y permanente.

---

### Gráfica 2: ¿Cuántas repeticiones (réplicas) necesitamos?
**Archivo:** [`fig/f2_replicas.png`](fig/f2_replicas.png)

![Gráfica 2 - Número de Réplicas](fig/f2_replicas.png)

- **¿Qué muestra?**  
  Muestra cómo el margen de error disminuye a medida que realizamos más repeticiones de la simulación.
- **¿Cómo se calculó en el código?**  
  Se inició con una prueba de 10 réplicas, donde el error era superior al 10%. Mediante una fórmula estadística estándar de intervalos de confianza, el código calculó cuántas réplicas eran necesarias para que el error fuera menor al 5%.
- **Conclusión práctica:**  
  Con **43 réplicas** se logra un margen de error de solo el **3.7%**, lo que garantiza que los resultados obtenidos son estadísticamente confiables y no fruto de la casualidad.

---

### Gráfica 3: Comparación entre los 3 cajeros (Punto 1)
**Archivo:** [`fig/f3_cajeros.png`](fig/f3_cajeros.png)

![Gráfica 3 - Comparativa Cajeros](fig/f3_cajeros.png)

- **¿Qué muestra?**  
  Compara el tiempo que pasan los clientes en cada uno de los 3 cajeros (espera en fila + tiempo pagando).
- **¿Cómo se calculó en el código?**  
  Se midió el promedio de las 43 réplicas en cada cajero:
  - **Cajero 1:** Promedio de **18.47 minutos** (el menor tiempo).
  - **Cajero 2:** Promedio de **19.35 minutos**.
  - **Cajero 3:** Promedio de **19.37 minutos** (el mayor tiempo).
  Para verificar si el Cajero 3 era realmente más lento o si era solo variación aleatoria, se aplicó una prueba estadística llamada ANOVA ($p = 0.1015$).
- **Conclusión práctica:**  
  Como el valor $p$ es mayor a 0.05, **los tres cajeros funcionan exactamente igual**. La pequeña diferencia de segundos entre ellos se debe únicamente al azar del día a día.

---

### Gráfica 4: ¿Cuánto tarda cada tipo de usuario? (Punto 2)
**Archivo:** [`fig/f4_tipos.png`](fig/f4_tipos.png)

![Gráfica 4 - Usuarios por Tipo](fig/f4_tipos.png)

- **¿Qué muestra?**  
  La proporción de clientes de cada tipo que pasaron por los cajeros y cuánto tiempo tardaron en total.
- **¿Cómo se calculó en el código?**  
  Se contaron los usuarios atendidos durante las simulaciones: 25.0% rápidos, 20.0% normales, 27.5% lentos y 27.5% muy lentos. Una prueba de Chi-cuadrado confirmó que la mezcla generada es idéntica a la solicitada en el enunciado.
- **Conclusión práctica:**  
  La gráfica demuestra el **bloqueo en las filas**: un usuario rápido tarda en la fila casi lo mismo que un usuario lento (unos 16 minutos), porque tiene la mala suerte de quedar atrapado detrás de alguien que se demora 6 minutos pagando.

---

### Gráfica 5: Antes y Después de eliminar el arranque (Punto 5)
**Archivo:** [`fig/f8_transitorio.png`](fig/f8_transitorio.png)

![Gráfica 5 - Eliminación del Transitorio](fig/f8_transitorio.png)

- **¿Qué muestra?**  
  Compara los resultados calculados teniendo en cuenta el arranque en frío (con transitorio) frente a los resultados cuando el parqueadero ya está operando a plenitud (sin transitorio).
- **¿Cómo se calculó en el código?**  
  Se calcularon dos promedios: uno con los 6,000 usuarios desde el inicio y otro descartando los primeros 149.
- **Conclusión práctica:**  
  Si incluimos los primeros clientes del día (que encuentran el cajero solo y no hacen fila), el tiempo promedio parece menor (18.98 min). Al eliminarlos, se obtiene el valor real de congestión (**19.06 min**). Eliminar el transitorio evita engañarnos con un promedio artificialmente bajo.

---

### Gráfica 6: Comparación de soluciones y toma de decisiones (Punto 3)
**Archivo:** [`fig/f5_escenarios.png`](fig/f5_escenarios.png)

![Gráfica 6 - Escenarios de Mejora](fig/f5_escenarios.png)

- **¿Qué muestra?**  
  Compara la situación actual frente a 5 posibles soluciones evaluadas por el equipo.
- **Criterios para considerar buena una solución:**
  1. Que la espera promedio en fila sea menor a **5 minutos**.
  2. Que la probabilidad de esperar más de 5 minutos sea menor al **20%**.
  3. Que los cajeros no estén sobrecargados (menos del 90% de ocupación).
- **¿Qué revela la gráfica?**
  - **3 cajeros independientes (actual):** Espera de **15.65 minutos** y el **61%** de la gente espera más de 5 minutos. ❌ **Inaceptable**.
  - **4 cajeros independientes:** La espera baja a 6.5 minutos, pero todavía el 37% de la gente espera demasiado. ❌ **Insuficiente**.
  - **4 cajeros con Fila Única (Serpentín):** La espera promedio cae a solo **0.72 minutos (43 segundos)** y solo el **4%** espera más de 5 minutos. ✅ **La solución perfecta**.

---

### Gráficas 7 y 8: Verificación y Validación del Modelo (Punto 4)
**Archivos:** [`fig/f6_vv_flujo.png`](fig/f6_vv_flujo.png) y [`fig/f7_validacion.png`](fig/f7_validacion.png)

![Gráfica 7 - Flujo de V&V](fig/f6_vv_flujo.png)
![Gráfica 8 - Validación](fig/f7_validacion.png)

- **¿Qué significan estos conceptos?**
  - **Verificación:** ¿El código está bien programado?  
    *Prueba:* Se comparó el método rápido de Lindley contra un simulador paso a paso por eventos. La diferencia entre ambos fue de cero ($0.00000000001$), lo que confirma que no hay errores de programación.
  - **Calibración:** ¿Los datos coinciden con lo pedido?  
    *Prueba:* Se comprobó que las llegadas y tiempos de atención coincidieran con la tabla del centro comercial con menos del 0.5% de variación.
  - **Validación:** ¿La simulación coincide con las fórmulas teóricas de matemáticas?  
    *Prueba:* Se comparó la simulación contra las fórmulas de colas $M/M/1$ y $M/G/1$ (Pollaczek-Khinchine). Como muestra la Gráfica 8, las barras grises (teoría) y azules (simulación) son idénticas.

---

## 💡 Conclusión y Recomendación Final

### ¿Con 3 cajeros es suficiente?
> **NO, NO ES SUFICIENTE.**  
> Mantener 3 cajeros con filas independientes causa esperas promedio de más de **15 minutos y medio**, y más de 6 de cada 10 clientes sufren demoras excesivas. Esto genera congestión en las salidas del parqueadero, quejas continuas y una mala imagen para el centro comercial.

### ¿Cuál es la mejor solución?
Recomendamos implementar la **Alternativa E**:
1. **Instalar 1 cajero adicional** en cada punto de salida (para un total de 4 cajeros).
2. **Cambiar a un sistema de FILA ÚNICA (tipo banco o aeropuerto / serpentín):**
   - Todos los clientes hacen una sola fila central.
   - Tan pronto como cualquiera de los 4 cajeros se desocupa, pasa el siguiente de la fila.

### ¿Por qué esta solución es la mejor?
- **La espera cae un 95%:** Pasa de 15.65 minutos a solo **43 segundos**.
- **Se acaba la injusticia de las filas:** Si un usuario muy lento tarda 6 minutos en un cajero, no perjudica a nadie; los clientes rápidos siguen pasando de inmediato por los otros 3 cajeros libres.
- **Fácil de implementar:** Solo requiere postes con cinta separadora para ordenar la fila única y añadir el cuarto cajero.

---

## 🚀 ¿Cómo ejecutar la simulación?

### En Google Colab (Recomendado):
1. Descarga o abre [`Laboratorio_Parqueaderos_Colab.ipynb`](Laboratorio_Parqueaderos_Colab.ipynb) en tu cuenta de Google Colab.
2. Haz clic en el menú superior: **Entorno de ejecución > Ejecutar todas**.
3. En menos de un minuto, todo el modelo correrá automáticamente, imprimirá las tablas y generará las imágenes en la carpeta `fig/`.

---

## 📁 Archivos de esta entrega

- **[`Laboratorio_Parqueaderos_Colab.ipynb`](Laboratorio_Parqueaderos_Colab.ipynb):** Cuaderno con todo el código de simulación y gráficos.
- **[`Grupo_De_Trabajo5_Apellido_Nombre_problemaParqueadero.docx`](Grupo_De_Trabajo5_Apellido_Nombre_problemaParqueadero.docx):** Informe formal del trabajo con Introducción, Metodología, Resultados y Conclusiones.
- **[`Grupo_De_Trabajo5_Apellido_Nombre_problemaParqueadero.pdf`](Grupo_De_Trabajo5_Apellido_Nombre_problemaParqueadero.pdf):** Copia del informe en formato PDF.
- **[`fig/`](fig):** Carpeta con las 8 gráficas generadas.

---
**Integrantes del Grupo de Trabajo 5:**  
Sebastian Garces Cadavid · Sofia Miranda Cubides · Oscar Rene Peñaloza Ardila · Andres Mauricio Quintero Rios  
*Simulación de Sistemas — IU Digital de Antioquia*
