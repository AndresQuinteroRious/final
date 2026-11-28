
import matplotlib
matplotlib.use('Agg')
def display(*args):
    pass

# --- CELL 1 ---
# ============ 0. LIBRERÍAS Y PARÁMETROS ============
import numpy as np, pandas as pd, heapq, json, os, math, warnings
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from scipy import stats
warnings.filterwarnings("ignore")

os.makedirs("fig", exist_ok=True)
SEMILLA = 2026                      # semilla maestra: hace reproducible todo el estudio
RES = {}                            # diccionario donde se guardan los resultados para el informe

# Paleta apta para daltonismo (Okabe-Ito)
C = dict(azul="#0072B2", naranja="#E69F00", verde="#009E73", rojo="#D55E00",
         cielo="#56B4E9", rosa="#CC79A7", gris="#6B7280", negro="#222222")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 170, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25,
                     "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold"})

# --- Datos del enunciado (minutos) ---
TIPOS = ["Rápido", "Normal", "Lento", "Muy lento"]
SERV  = np.array([1., 3., 4., 6.])         # media del tiempo de uso (servicio) por tipo
LLEG  = np.array([3., 3., 5., 7.])         # media del tiempo entre llegadas por tipo
PROB  = np.array([.25, .20, .275, .275])   # proporción de cada tipo de usuario
N_CAJEROS = 3                              # cajeros por salida (filas independientes)

MEDIA_LLEG = float((PROB * LLEG).sum())    # 4.65 min entre llegadas a un cajero
MEDIA_SERV = float((PROB * SERV).sum())    # 3.60 min de servicio promedio
RHO = MEDIA_SERV / MEDIA_LLEG              # utilización teórica por cajero
LAM_TOT = N_CAJEROS / MEDIA_LLEG           # llegadas/min a toda la salida (3 flujos)

tabla = pd.DataFrame({"Tipo": TIPOS, "Servicio (min)": SERV, "Entre llegadas (min)": LLEG,
                      "μ=1/serv": 1/SERV, "λ=1/lleg": 1/LLEG, "ρ=λ/μ": (1/LLEG)/(1/SERV),
                      "Proporción": PROB})
display(tabla) if "display" in globals() else print(tabla)
print(f"\nMedia ponderada entre llegadas = {MEDIA_LLEG:.3f} min | servicio = {MEDIA_SERV:.3f} min | ρ por cajero = {RHO:.4f}")
RES["parametros"] = dict(media_lleg=MEDIA_LLEG, media_serv=MEDIA_SERV, rho=RHO, lam_tot=LAM_TOT)

# --- CELL 3 ---
def generar(R, N, rng, k=1.0, probs=PROB, llegada="tipo"):
    """Genera R secuencias de N usuarios: tipo, tiempo entre llegadas A y tiempo de servicio S.
    k  : factor de escala de los tiempos entre llegadas (k>1 => menos carga)
    llegada='tipo'    -> A ~ Exp(media_del_tipo * k)   (modelo del laboratorio)
    llegada='poisson' -> A ~ Exp(media_global * k)     (solo para validar con Pollaczek-Khinchine)"""
    tipo = rng.choice(4, size=(R, N), p=probs)
    if llegada == "tipo":
        A = rng.exponential(LLEG[tipo] * k)
    else:
        A = rng.exponential(MEDIA_LLEG * k, size=(R, N))
    S = rng.exponential(SERV[tipo])
    return tipo, A, S

def lindley(A, S):
    """Tiempo en cola de cada usuario en un servidor FIFO: Wq[i] = max(0, Wq[i-1] + S[i-1] - A[i])."""
    Wq = np.zeros_like(S)
    for i in range(1, S.shape[1]):
        Wq[:, i] = np.maximum(0.0, Wq[:, i-1] + S[:, i-1] - A[:, i])
    return Wq

def simular_eventos(A, S):
    """Simulador por eventos discretos de UN cajero (llegada / salida) con lista de eventos."""
    n = len(A); t_lleg = np.cumsum(A)
    eventos = [(t_lleg[i], 1, i) for i in range(n)]      # (tiempo, 1=llegada, id)
    heapq.heapify(eventos)
    ocupado, fila, inicio = False, [], np.zeros(n)
    while eventos:
        t, tipo_ev, i = heapq.heappop(eventos)
        if tipo_ev == 1:                                  # llegada
            if not ocupado:
                ocupado = True; inicio[i] = t
                heapq.heappush(eventos, (t + S[i], 0, i))
            else:
                fila.append(i)
        else:                                             # salida
            if fila:
                j = fila.pop(0); inicio[j] = t
                heapq.heappush(eventos, (t + S[j], 0, j))
            else:
                ocupado = False
    return inicio - t_lleg                                # tiempo en cola

def fila_unica(A, S, c):
    """Una sola fila FIFO atendida por c cajeros (solo para comparar estrategias)."""
    t = np.cumsum(A); libres = [0.0] * c; heapq.heapify(libres); Wq = np.empty(len(A))
    for i in range(len(A)):
        l = heapq.heappop(libres); ini = max(l, t[i]); Wq[i] = ini - t[i]
        heapq.heappush(libres, ini + S[i])
    return Wq

def ic_t(x, conf=0.95):
    """Media, desviación, error estándar, margen de error e IC t-Student (guía de la Semana 7)."""
    x = np.asarray(x, float); n = len(x); m = x.mean(); s = x.std(ddof=1) if n > 1 else 0.0
    se = s/np.sqrt(n); me = stats.t.ppf(1-(1-conf)/2, n-1)*se
    return dict(n=n, media=m, s=s, se=se, me=me, li=m-me, ls=m+me, er=100*me/m if m else np.nan)

print("Motores listos.")

# --- CELL 5 ---
N_USU = 6000        # usuarios simulados por cajero en cada réplica
VENT = 200          # ventana de la media móvil
TOL = 0.05          # tolerancia de la banda de estado estable
R_PILOTO = 600      # réplicas del piloto (x3 cajeros = 1800 secuencias)

rng = np.random.default_rng([SEMILLA, 0])
tipo_p, A_p, S_p = generar(R_PILOTO*N_CAJEROS, N_USU, rng)
Wq_p = lindley(A_p, S_p); W_p = Wq_p + S_p
W_p3 = W_p.reshape(R_PILOTO, N_CAJEROS, N_USU)

def eliminar_transitorio(media_i, vent=VENT, tol=TOL):
    """Algoritmo de eliminación del transitorio (Welch):
       1) suaviza la media por usuario con media móvil centrada
       2) estima el valor estable como el promedio del último 40 % de la corrida
       3) el corte d = primer índice desde el cual la media móvil queda siempre dentro de ±tol del valor estable"""
    ma = pd.Series(media_i).rolling(vent, center=True, min_periods=1).mean().values
    estable = ma[int(0.6*len(ma)):].mean()
    fuera = np.where(np.abs(ma - estable) > tol*estable)[0]
    d = int(fuera.max() + 1) if len(fuera) else 0
    return d, ma, estable

media_i = W_p.mean(axis=0)                       # media de W del usuario i sobre las 900 secuencias
D, ma, W_ESTABLE = eliminar_transitorio(media_i)
acum = np.cumsum(media_i) / np.arange(1, N_USU+1)  # promedio acumulado (técnica del promedio)
print(f"Corte del transitorio d = {D} usuarios | W estable ≈ {W_ESTABLE:.2f} min")
# sensibilidad del corte a la ventana
sens = {v: eliminar_transitorio(media_i, v, TOL)[0] for v in (200, 400, 800)}
print("Corte según ventana (ventanas < 200 son demasiado ruidosas con tolerancia 5 %):", sens)
RES["estado_estable"] = dict(D=D, W_estable=float(W_ESTABLE), vent=VENT, tol=TOL, N_usu=N_USU,
                             n_secuencias=R_PILOTO*N_CAJEROS, sens={str(k): v for k, v in sens.items()},
                             primer_W=float(media_i[0]), W_ini_500=float(media_i[:500].mean()))

fig, ax = plt.subplots(2, 2, figsize=(12, 7.5))
a = ax[0, 0]
a.plot(media_i, color=C["cielo"], lw=.6, alpha=.7, label="Media de W por usuario (1800 secuencias)")
a.plot(ma, color=C["azul"], lw=2, label=f"Media móvil (ventana {VENT})")
a.axhspan(W_ESTABLE*(1-TOL), W_ESTABLE*(1+TOL), color=C["verde"], alpha=.15, label="Banda ±5 % del valor estable")
a.axvline(D, color=C["rojo"], ls="--", lw=2, label=f"Corte del transitorio d = {D}")
a.set_title("(a) Media por usuario y corte del transitorio"); a.set_xlabel("Usuario i atendido"); a.set_ylabel("W (min)"); a.legend(fontsize=8)
a = ax[0, 1]
a.plot(acum, color=C["azul"], lw=2); a.axhline(W_ESTABLE, color=C["gris"], ls=":", label=f"Valor estable ≈ {W_ESTABLE:.1f}")
a.axvline(D, color=C["rojo"], ls="--"); a.set_ylim(W_ESTABLE*.6, W_ESTABLE*1.1)
a.set_title("(b) Promedio acumulado de W"); a.set_xlabel("Usuario i atendido"); a.set_ylabel("W acumulado (min)"); a.legend(fontsize=8)
a = ax[1, 0]
for v, col in zip((100, 200, 400, 800), (C["naranja"], C["verde"], C["azul"], C["rosa"])):
    a.plot(pd.Series(media_i).rolling(v, center=True, min_periods=1).mean(), color=col, lw=1.6, label=f"Ventana {v}")
a.axvline(D, color=C["rojo"], ls="--"); a.set_xlim(0, 1500)
a.set_title("(c) Sensibilidad a la ventana (método de Welch)"); a.set_xlabel("Usuario i atendido"); a.set_ylabel("W (min)"); a.legend(fontsize=8)
a = ax[1, 1]
for c_, col in zip(range(3), (C["azul"], C["naranja"], C["verde"])):
    a.plot(pd.Series(W_p3[:, c_, :].mean(0)).rolling(VENT, center=True, min_periods=1).mean(), color=col, lw=1.6, label=f"Cajero {c_+1}")
a.axvline(D, color=C["rojo"], ls="--"); a.set_title("(d) Media móvil por cajero"); a.set_xlabel("Usuario i atendido"); a.set_ylabel("W (min)"); a.legend(fontsize=8)
fig.suptitle("Determinación del estado estable (técnica del promedio)", fontweight="bold", y=1.0)
fig.tight_layout(); fig.savefig("fig/f1_estado_estable.png"); plt.show()

# --- CELL 6 ---
# --- Paso B: número de réplicas con el algoritmo iterativo de IC (guía Semana 7) ---
def correr_bloque(n, bloque):
    """n réplicas completas (3 cajeros x N_USU usuarios) con semilla propia del bloque."""
    rng = np.random.default_rng([SEMILLA, 100 + bloque])
    tipo, A, S = generar(n*N_CAJEROS, N_USU, rng)
    Wq = lindley(A, S)
    sh = (n, N_CAJEROS, N_USU)
    return tipo.reshape(sh), A.reshape(sh), S.reshape(sh), Wq.reshape(sh)

def Y_replica(S, Wq):
    """Variable de salida por réplica y cajero: W medio del régimen estable (usuarios >= D)."""
    return (Wq + S)[:, :, D:].mean(axis=2)

ER_MAX, CONF = 5.0, 0.95
bloques, n_obj, hist = [], 10, []
while True:
    actual = sum(len(b[0]) for b in bloques)
    if n_obj > actual:
        bloques.append(correr_bloque(n_obj - actual, len(bloques)))
    tipo_t = np.concatenate([b[0] for b in bloques]); A_t = np.concatenate([b[1] for b in bloques])
    S_t = np.concatenate([b[2] for b in bloques]); Wq_t = np.concatenate([b[3] for b in bloques])
    Y = Y_replica(S_t, Wq_t); n = len(Y)
    er = np.array([ic_t(Y[:, c_])["er"] for c_ in range(3)])
    hist.append(dict(n=n, er_c1=er[0], er_c2=er[1], er_c3=er[2], er_max=er.max()))
    print(f"n = {n:4d} réplicas | error relativo por cajero = {np.round(er,2)} %  -> máx {er.max():.2f} %")
    if er.max() <= ER_MAX: break
    n_obj = max(int(np.ceil(n * (er.max()/ER_MAX)**2)), n + 1)      # paso 7 de la guía

R_FINAL = n
TIPO, A_ALL, S_ALL, WQ_ALL = tipo_t, A_t, S_t, Wq_t     # base de datos final: (R, 3, N_USU)
W_ALL = WQ_ALL + S_ALL
RES["replicas"] = dict(R=int(R_FINAL), hist=hist, er_max=ER_MAX, conf=CONF)
print(f"\n>>> Número de réplicas definido: {R_FINAL}")

fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
ns = [h["n"] for h in hist]
for key, col, lab in zip(("er_c1", "er_c2", "er_c3"), (C["azul"], C["naranja"], C["verde"]), ("Cajero 1", "Cajero 2", "Cajero 3")):
    ax[0].plot(ns, [h[key] for h in hist], "o-", color=col, label=lab)
ax[0].axhline(ER_MAX, color=C["rojo"], ls="--", label="Límite 5 %"); ax[0].set_xlabel("Número de réplicas n"); ax[0].set_ylabel("Error relativo del IC 95 % (%)")
ax[0].set_title("Algoritmo iterativo de réplicas"); ax[0].legend(fontsize=8)
for c_, col in zip(range(3), (C["azul"], C["naranja"], C["verde"])):
    cm = np.cumsum(Y[:, c_]) / np.arange(1, R_FINAL+1)
    ax[1].plot(cm, color=col, lw=1.8, label=f"Cajero {c_+1}")
ax[1].axhline(W_ESTABLE, color=C["gris"], ls=":"); ax[1].set_xlabel("Réplicas acumuladas"); ax[1].set_ylabel("Media acumulada de W (min)")
ax[1].set_title("Convergencia de la media entre réplicas"); ax[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig("fig/f2_replicas.png"); plt.show()

# --- CELL 8 ---
Wq_s, S_s, W_s = WQ_ALL[:, :, D:], S_ALL[:, :, D:], W_ALL[:, :, D:]
T_s = np.cumsum(A_ALL, axis=2)[:, :, -1] - np.cumsum(A_ALL, axis=2)[:, :, D]      # duración del tramo estable
filas, pt1 = [], {}
for c_ in range(3):
    y = W_s[:, c_, :].mean(axis=1); st = ic_t(y)
    ycola = Wq_s[:, c_, :].mean(axis=1); yserv = S_s[:, c_, :].mean(axis=1)
    util = (S_s[:, c_, :].sum(axis=1) / T_s[:, c_])
    pt1[f"Cajero {c_+1}"] = dict(W=st, Wq=ic_t(ycola), serv=ic_t(yserv), util=ic_t(util), p5=float((Wq_s[:, c_, :] > 5).mean()))
    filas.append({"Cajero": f"Cajero {c_+1}", "Media W": st["media"], "Desv. est.": st["s"], "Mínimo": y.min(), "Máximo": y.max(),
                  "IC95 inf": st["li"], "IC95 sup": st["ls"], "Wq medio": ycola.mean(), "Uso medio": yserv.mean(), "Utilización": util.mean()})
t1 = pd.DataFrame(filas).round(3); print(t1.to_string(index=False))
medias = t1["Media W"].values
menor, mayor = int(np.argmin(medias)) + 1, int(np.argmax(medias)) + 1
F, pF = stats.f_oneway(*[W_s[:, c_, :].mean(axis=1) for c_ in range(3)])
print(f"\nCajero con MENOR tiempo promedio: {menor} ({medias.min():.2f} min) | MAYOR: {mayor} ({medias.max():.2f} min)")
print(f"ANOVA entre cajeros: F = {F:.3f}, p = {pF:.4f} -> {'diferencia significativa' if pF < .05 else 'diferencia NO significativa (solo azar)'}")
RES["punto1"] = dict(tabla=t1.to_dict("records"), menor=menor, mayor=mayor, F=float(F), pF=float(pF), detalle=pt1,
                     W_global=ic_t(W_s.mean(axis=2).mean(axis=1)))

fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
x = np.arange(3); cols = [C["azul"], C["naranja"], C["verde"]]
ax[0].bar(x, t1["Media W"], yerr=[t1["Media W"]-t1["IC95 inf"], t1["IC95 sup"]-t1["Media W"]], color=cols, capsize=6, alpha=.9)
ax[0].set_xticks(x, t1["Cajero"]); ax[0].set_ylabel("Tiempo medio en el sistema W (min)"); ax[0].set_title("Media por cajero con IC 95 %")
ax[0].set_ylim(t1["IC95 inf"].min()*.85, t1["IC95 sup"].max()*1.05)
for i, v in enumerate(t1["Media W"]): ax[0].text(i, v+.15, f"{v:.2f}", ha="center", fontsize=9)
bp = ax[1].boxplot([W_s[:, c_, :].mean(axis=1) for c_ in range(3)], patch_artist=True); ax[1].set_xticklabels(list(t1["Cajero"]))
for p_, col in zip(bp["boxes"], cols): p_.set_facecolor(col); p_.set_alpha(.6)
ax[1].set_title("Dispersión de la media entre réplicas"); ax[1].set_ylabel("W medio por réplica (min)")
fig.tight_layout(); fig.savefig("fig/f3_cajeros.png"); plt.show()

# --- CELL 10 ---
tipo_s = TIPO[:, :, D:]
n_est = tipo_s.shape[2]
cuentas = np.stack([(tipo_s == k).sum(axis=(1, 2)) for k in range(4)], axis=1)     # (R, 4) usuarios por tipo en los 3 cajeros
total_rep = cuentas.sum(axis=1)
horas = T_s.mean(axis=1).mean() / 60                                                   # horas simuladas por cajero en el tramo
fil2 = []
for k in range(4):
    m_t = (tipo_s == k)
    w_k = W_s[m_t].mean(); wq_k = Wq_s[m_t].mean()
    por_hora = cuentas[:, k].mean() / (T_s.mean() / 60) / 3 * 3     # usuarios/hora entre los 3 cajeros
    fil2.append({"Tipo": TIPOS[k], "Usuarios prom./réplica (3 cajeros)": cuentas[:, k].mean(), "Desv. est.": cuentas[:, k].std(ddof=1),
                 "Proporción obs. (%)": 100*cuentas[:, k].sum()/cuentas.sum(), "Proporción esperada (%)": 100*PROB[k],
                 "Usuarios/hora (3 cajeros)": por_hora, "Prom. por cajero": cuentas[:, k].mean()/3,
                 "Wq medio (min)": wq_k, "W medio (min)": w_k, "Uso medio (min)": SERV[k]})
t2 = pd.DataFrame(fil2); print(t2.round(3).to_string(index=False))
chi2, p_chi = stats.chisquare(cuentas.sum(axis=0), f_exp=PROB*cuentas.sum())
print(f"\nχ² de bondad de ajuste de las proporciones: χ² = {chi2:.3f}, p = {p_chi:.4f}")
RES["punto2"] = dict(tabla=t2.round(4).to_dict("records"), chi2=float(chi2), p_chi=float(p_chi), usuarios_rep=float(total_rep.mean()), n_est=int(n_est))

fig, ax = plt.subplots(1, 3, figsize=(14, 4.2)); cols4 = [C["verde"], C["azul"], C["naranja"], C["rojo"]]
ax[0].bar(TIPOS, t2["Usuarios prom./réplica (3 cajeros)"], color=cols4)
ax[0].plot(TIPOS, PROB*total_rep.mean(), "k_", ms=28, mew=2, label="Esperado"); ax[0].legend(); ax[0].set_title("Usuarios por tipo (promedio por réplica)")
ax[0].set_ylabel("Usuarios en los 3 cajeros")
ax[1].bar(TIPOS, t2["Proporción obs. (%)"], color=cols4, alpha=.9); ax[1].plot(TIPOS, 100*PROB, "k_", ms=28, mew=2); ax[1].set_title("Proporción observada vs esperada (%)")
w = .38; xx = np.arange(4)
ax[2].bar(xx-w/2, t2["Wq medio (min)"], w, color=C["naranja"], label="Espera en cola Wq"); ax[2].bar(xx+w/2, t2["W medio (min)"], w, color=C["azul"], label="Tiempo en sistema W")
ax[2].set_xticks(xx, TIPOS); ax[2].set_title("Tiempos medios por tipo de usuario"); ax[2].set_ylabel("min"); ax[2].legend(fontsize=8)
fig.tight_layout(); fig.savefig("fig/f4_tipos.png"); plt.show()

# --- CELL 12 ---
# Estadísticas CON transitorio (todos los usuarios desde el arranque en vacío) y SIN transitorio (usuarios >= D)
y_con = W_ALL.mean(axis=2); y_sin = W_ALL[:, :, D:].mean(axis=2)
fil5 = []
for c_ in range(3):
    a_, b_ = ic_t(y_con[:, c_]), ic_t(y_sin[:, c_])
    fil5.append({"Cajero": f"Cajero {c_+1}", "Media con transitorio": a_["media"], "IC95 con (±)": a_["me"],
                 "Media sin transitorio": b_["media"], "IC95 sin (±)": b_["me"], "Sesgo (%)": 100*(a_["media"]-b_["media"])/b_["media"]})
a_, b_ = ic_t(y_con.mean(1)), ic_t(y_sin.mean(1))
fil5.append({"Cajero": "Global", "Media con transitorio": a_["media"], "IC95 con (±)": a_["me"], "Media sin transitorio": b_["media"],
             "IC95 sin (±)": b_["me"], "Sesgo (%)": 100*(a_["media"]-b_["media"])/b_["media"]})
t5 = pd.DataFrame(fil5); print(t5.round(3).to_string(index=False))
RES["punto5"] = dict(tabla=t5.round(4).to_dict("records"), D=D)

med_all = W_ALL.reshape(-1, N_USU).mean(axis=0)
ma_all = pd.Series(med_all).rolling(VENT, center=True, min_periods=1).mean().values
fig, ax = plt.subplots(2, 2, figsize=(12, 7.5))
a = ax[0, 0]; a.plot(med_all, color=C["cielo"], lw=.6); a.plot(ma_all, color=C["azul"], lw=2)
a.axvspan(0, D, color=C["rojo"], alpha=.15, label=f"Transitorio (0–{D})"); a.axvline(D, color=C["rojo"], ls="--")
a.set_title("ANTES: media por usuario con transitorio"); a.set_xlabel("Usuario i"); a.set_ylabel("W (min)"); a.legend(fontsize=8)
a = ax[0, 1]; idx = np.arange(D, N_USU); a.plot(idx, med_all[D:], color=C["cielo"], lw=.6); a.plot(idx, ma_all[D:], color=C["verde"], lw=2)
a.axhline(med_all[D:].mean(), color=C["gris"], ls=":", label=f"Media estable = {med_all[D:].mean():.2f}")
a.set_title("DESPUÉS: media por usuario sin transitorio"); a.set_xlabel("Usuario i"); a.set_ylabel("W (min)"); a.legend(fontsize=8)
a = ax[1, 0]
a.plot(np.cumsum(med_all)/np.arange(1, N_USU+1), color=C["rojo"], lw=2, label="Con transitorio (desde i=1)")
a.plot(idx, np.cumsum(med_all[D:])/np.arange(1, N_USU-D+1), color=C["verde"], lw=2, label=f"Sin transitorio (desde i={D})")
a.set_title("Promedio acumulado de W: antes vs después"); a.set_xlabel("Usuario i"); a.set_ylabel("W acumulado (min)"); a.legend(fontsize=8)
a = ax[1, 1]; x = np.arange(4); w = .38
a.bar(x-w/2, t5["Media con transitorio"], w, yerr=t5["IC95 con (±)"], color=C["rojo"], alpha=.8, capsize=4, label="Con transitorio")
a.bar(x+w/2, t5["Media sin transitorio"], w, yerr=t5["IC95 sin (±)"], color=C["verde"], alpha=.85, capsize=4, label="Sin transitorio")
a.set_xticks(x, t5["Cajero"]); a.set_ylim(15, 22); a.set_title("Media de W por cajero e IC 95 %"); a.set_ylabel("min"); a.legend(fontsize=8)
fig.suptitle("Eliminación del estado transitorio", fontweight="bold", y=1.0); fig.tight_layout(); fig.savefig("fig/f8_transitorio.png"); plt.show()

# --- CELL 14 ---
def simular_grupo(tipo_grupo, c, modo, R, N, seed, f_g):
    """Simula un grupo de usuarios (subconjunto de tipos) atendido por c cajeros.
       modo='indep' : c filas independientes | modo='unica': una fila única atendida por los c cajeros."""
    probs = np.zeros(4); probs[tipo_grupo] = PROB[tipo_grupo]; probs = probs / probs.sum()
    m_g = float((probs*LLEG).sum())
    tasa_q = LAM_TOT * f_g / (c if modo == "indep" else 1)       # llegadas/min por fila
    k = (1/tasa_q) / m_g                                         # escala para lograr esa tasa
    rng = np.random.default_rng([SEMILLA, seed])
    if modo == "indep":
        tipo, A, S = generar(R*c, N, rng, k=k, probs=probs); Wq = lindley(A, S)
        sh = (R, c, N); tipo, A, S, Wq = tipo.reshape(sh), A.reshape(sh), S.reshape(sh), Wq.reshape(sh)
    else:
        tipo, A, S = generar(R, N, rng, k=k, probs=probs)
        Wq = np.stack([fila_unica(A[r], S[r], c) for r in range(R)])[:, None, :]
        tipo, A, S = tipo[:, None, :], A[:, None, :], S[:, None, :]
    sl = slice(D, None)
    Wq_s, S_s, tp = Wq[:, :, sl], S[:, :, sl], tipo[:, :, sl]
    T = np.cumsum(A, axis=2)[:, :, -1] - np.cumsum(A, axis=2)[:, :, D]
    util = S_s.sum(axis=2) / (T * (c if modo == "unica" else 1))
    out = dict(Wq=Wq_s.mean(axis=(1, 2)), W=(Wq_s+S_s).mean(axis=(1, 2)), P5=(Wq_s > 5).mean(axis=(1, 2)),
               util=util.mean(axis=1), Lq=tasa_q*Wq_s.mean(axis=(1, 2)), tasa_q=tasa_q)
    out["Wq_tipo"] = np.stack([np.where((tp == k_).any(axis=(1, 2)), np.array([Wq_s[r][tp[r] == k_].mean() if (tp[r] == k_).any() else np.nan for r in range(R)]), np.nan) for k_ in range(4)], axis=1)
    return out

R_ESC, N_ESC = 60, 4500
F_RN = PROB[:2].sum(); F_LM = PROB[2:].sum()
ESCENARIOS = {
    "A. 3 cajeros, filas independientes (actual)":      [([0, 1, 2, 3], 3, "indep", 1.0)],
    "B. 4 cajeros, filas independientes":               [([0, 1, 2, 3], 4, "indep", 1.0)],
    "C. 5 cajeros, filas independientes":               [([0, 1, 2, 3], 5, "indep", 1.0)],
    "D. 3 cajeros, fila única":                          [([0, 1, 2, 3], 3, "unica", 1.0)],
    "E. 4 cajeros, fila única":                          [([0, 1, 2, 3], 4, "unica", 1.0)],
    "F. 4 cajeros especializados (1 rápidos/normales + 3 lentos)": [([0, 1], 1, "indep", F_RN), ([2, 3], 3, "indep", F_LM)],
}
LIM = dict(Wq=5.0, P5=0.20, util=0.90, Lq=5.0)
res_esc, sem = {}, 1000
for nombre, grupos in ESCENARIOS.items():
    sem += 10
    outs = [simular_grupo(tg, c, modo, R_ESC, N_ESC, sem+i, f) for i, (tg, c, modo, f) in enumerate(grupos)]
    fs = [g[3] for g in grupos]; cajeros = sum(g[1] for g in grupos)
    comb = lambda key: sum(f*o[key] for f, o in zip(fs, outs))
    Wq_r, W_r, P5_r = comb("Wq"), comb("W"), comb("P5")
    util_max = np.max([o["util"] for o in outs], axis=0); Lq_max = np.max([o["Lq"] for o in outs], axis=0)
    wqt = np.nanmean(np.concatenate([o["Wq_tipo"][:, :, None] for o in outs], axis=2), axis=2)
    r = dict(cajeros=cajeros, Wq=ic_t(Wq_r), W=ic_t(W_r), P5=ic_t(P5_r), util=ic_t(util_max), Lq=ic_t(Lq_max),
             Wq_tipo=[float(np.nanmean(wqt[:, k])) for k in range(4)])
    r["cumple"] = bool(r["Wq"]["ls"] <= LIM["Wq"] and r["P5"]["ls"] <= LIM["P5"] and r["util"]["ls"] <= LIM["util"] and r["Lq"]["ls"] <= LIM["Lq"])
    res_esc[nombre] = r
filas3 = [{"Escenario": n, "Cajeros": r["cajeros"], "ρ máx.": r["util"]["media"], "Wq (min)": r["Wq"]["media"], "Wq IC sup": r["Wq"]["ls"],
           "P(Wq>5)": r["P5"]["media"], "P5 IC sup": r["P5"]["ls"], "Lq máx.": r["Lq"]["media"], "W (min)": r["W"]["media"],
           "Wq Muy lento": r["Wq_tipo"][3], "¿Cumple?": "SÍ" if r["cumple"] else "NO"} for n, r in res_esc.items()]
t3 = pd.DataFrame(filas3); print(t3.round(3).to_string(index=False))
cumplen = [(r["cajeros"], r["Wq"]["media"], n) for n, r in res_esc.items() if r["cumple"]]
ELEGIDO = sorted(cumplen)[0][2] if cumplen else None
print("\nEscenario recomendado:", ELEGIDO)
RES["punto3"] = dict(tabla=t3.round(4).to_dict("records"), elegido=ELEGIDO, limites=LIM, R=R_ESC, N=N_ESC,
                     detalle={n: {k: v for k, v in r.items()} for n, r in res_esc.items()})

fig, ax = plt.subplots(1, 3, figsize=(15, 4.6)); nombres = [n.split(".")[0] for n in res_esc]
colsE = [C["rojo"] if not r["cumple"] else C["verde"] for r in res_esc.values()]
for a, key, lim, tit in zip(ax, ("Wq", "P5", "util"), (5, .2, .9), ("Espera media en cola Wq (min)", "P(espera > 5 min)", "Utilización máx. por cajero")):
    v = [r[key]["media"] for r in res_esc.values()]; e = [r[key]["me"] for r in res_esc.values()]
    a.bar(nombres, v, yerr=e, color=colsE, capsize=4, alpha=.9); a.axhline(lim, color=C["negro"], ls="--", lw=1.5, label=f"Límite = {lim}")
    a.set_title(tit); a.legend(fontsize=8)
    for i, vv in enumerate(v): a.text(i, vv+e[i]+.01*max(v), f"{vv:.2f}", ha="center", fontsize=8)
fig.suptitle("Comparación de estrategias (verde = cumple los 4 criterios a la vez; rojo = incumple al menos uno)", fontweight="bold", y=.99)
fig.tight_layout(rect=[0, 0, 1, .93]); fig.savefig("fig/f5_escenarios.png"); plt.show()

# --- CELL 16 ---
VV = {}
# ---------- VERIFICACIÓN ----------
# V1: eventos discretos vs Lindley (mismos números aleatorios)
dif = []
for r in range(5):
    wq_ev = simular_eventos(A_ALL[r, 0, :2000], S_ALL[r, 0, :2000])
    wq_li = lindley(A_ALL[r, 0:1, :2000], S_ALL[r, 0:1, :2000])[0]
    dif.append(np.abs(wq_ev - wq_li).max())
VV["v1_dif_max"] = float(max(dif))
# V2: fila única con c=1 coincide con Lindley
VV["v2_dif_max"] = float(np.abs(fila_unica(A_ALL[0, 0, :2000], S_ALL[0, 0, :2000], 1) - WQ_ALL[0, 0, :2000]).max())
# V3: proporciones por tipo (chi-cuadrado) y distribución exponencial (KS) de A y S
rng = np.random.default_rng([SEMILLA, 7]); tp, Ag, Sg = generar(1, 400000, rng); tp, Ag, Sg = tp[0], Ag[0], Sg[0]
VV["v3_chi2"] = [float(v) for v in stats.chisquare(np.bincount(tp, minlength=4), f_exp=PROB*len(tp))]
ks = []
for k in range(4):
    a_ = Ag[tp == k][:5000]/LLEG[k]; s_ = Sg[tp == k][:5000]/SERV[k]
    ks.append(dict(tipo=TIPOS[k], p_llegadas=float(stats.kstest(a_, "expon").pvalue), p_servicio=float(stats.kstest(s_, "expon").pvalue)))
VV["v3_ks"] = ks
# V4: casos extremos
rng = np.random.default_rng([SEMILLA, 8])
_, A_x, S_x = generar(40, 3000, rng, k=1000.0); VV["v4_carga_nula_Wq"] = float(lindley(A_x, S_x).mean())            # sin carga => Wq ~ 0
rng = np.random.default_rng([SEMILLA, 9])
_, A_x, S_x = generar(40, 20000, rng, k=0.5); wq_x = lindley(A_x, S_x); VV["v4_sobrecarga"] = [float(wq_x[:, :1000].mean()), float(wq_x[:, -1000:].mean())]
# V5: reproducibilidad
r1 = lindley(*generar(2, 500, np.random.default_rng(5))[1:]); r2 = lindley(*generar(2, 500, np.random.default_rng(5))[1:])
VV["v5_repro"] = bool(np.array_equal(r1, r2))
# V6: no negatividad y conservación
VV["v6_min_Wq"] = float(WQ_ALL.min())
print("Verificación:", {k: v for k, v in VV.items() if k != "v3_ks"})
print(pd.DataFrame(ks).round(3).to_string(index=False))

# ---------- CALIBRACIÓN ----------
cal = []
for k in range(4):
    cal.append(dict(Parametro=f"Media entre llegadas {TIPOS[k]}", Objetivo=LLEG[k], Simulado=Ag[tp == k].mean(), ErrorPct=100*(Ag[tp == k].mean()-LLEG[k])/LLEG[k]))
    cal.append(dict(Parametro=f"Media de servicio {TIPOS[k]}", Objetivo=SERV[k], Simulado=Sg[tp == k].mean(), ErrorPct=100*(Sg[tp == k].mean()-SERV[k])/SERV[k]))
    cal.append(dict(Parametro=f"Proporción {TIPOS[k]}", Objetivo=PROB[k], Simulado=(tp == k).mean(), ErrorPct=100*((tp == k).mean()-PROB[k])/PROB[k]))
cal.append(dict(Parametro="Media entre llegadas global", Objetivo=MEDIA_LLEG, Simulado=Ag.mean(), ErrorPct=100*(Ag.mean()-MEDIA_LLEG)/MEDIA_LLEG))
cal.append(dict(Parametro="Media de servicio global", Objetivo=MEDIA_SERV, Simulado=Sg.mean(), ErrorPct=100*(Sg.mean()-MEDIA_SERV)/MEDIA_SERV))
util_obs = float(np.mean(S_s.sum(axis=2) / T_s))
cal.append(dict(Parametro="Utilización ρ por cajero", Objetivo=RHO, Simulado=util_obs, ErrorPct=100*(util_obs-RHO)/RHO))
calib = pd.DataFrame(cal); print(calib.round(4).to_string(index=False))
VV["calibracion"] = calib.round(5).to_dict("records")
VV["calib_ajustes"] = dict(D=D, N_usu=N_USU, R=int(R_FINAL), vent=VENT)

# ---------- VALIDACIÓN ----------
# (a) M/M/1 puro por tipo vs fórmulas analíticas
val = []; crec = None
for k in range(4):
    lam, mu = 1/LLEG[k], 1/SERV[k]; rho = lam/mu
    pr = np.zeros(4); pr[k] = 1
    rng = np.random.default_rng([SEMILLA, 20+k])
    _, A_k, S_k = generar(40, 60000, rng, probs=pr); Wq_k = lindley(A_k, S_k)
    if rho >= 1:
        crec = [float((Wq_k[:, :n].mean())) for n in (1000, 5000, 20000, 60000)]
        val.append(dict(Tipo=TIPOS[k], rho=rho, W_teo=np.inf, W_sim=float((Wq_k+S_k).mean()), W_li=np.nan, W_ls=np.nan, Wq_teo=np.inf, Wq_sim=float(Wq_k.mean()), p=np.nan, contiene="Inestable (ρ=1)"))
        continue
    W_teo, Wq_teo = 1/(mu-lam), rho/(mu-lam)
    y = (Wq_k + S_k)[:, 10000:].mean(axis=1); st = ic_t(y); yq = Wq_k[:, 10000:].mean(axis=1); stq = ic_t(yq)
    p = float(stats.ttest_1samp(y, W_teo).pvalue)
    val.append(dict(Tipo=TIPOS[k], rho=rho, W_teo=W_teo, W_sim=st["media"], W_li=st["li"], W_ls=st["ls"], Wq_teo=Wq_teo, Wq_sim=stq["media"], p=p,
                    contiene="Sí" if st["li"] <= W_teo <= st["ls"] else "No"))
valdf = pd.DataFrame(val); print(valdf.round(3).to_string(index=False)); print("Crecimiento Wq (tipo Normal, ρ=1) con n=1e3,5e3,2e4,6e4:", np.round(crec, 2))
VV["validacion_mm1"] = valdf.replace({np.inf: None, np.nan: None}).to_dict("records"); VV["crec_normal"] = crec
# (b) mezcla de usuarios con llegadas Poisson vs Pollaczek-Khinchine (M/G/1 exacta)
ES2 = float((PROB*2*SERV**2).sum()); lam_m = 1/MEDIA_LLEG
Wq_pk = lam_m*ES2/(2*(1-RHO)); W_pk = Wq_pk + MEDIA_SERV
rng = np.random.default_rng([SEMILLA, 30]); _, A_m, S_m = generar(80, 60000, rng, llegada="poisson"); Wq_m = lindley(A_m, S_m)
ym = (Wq_m + S_m)[:, 10000:].mean(axis=1); stm = ic_t(ym); pm = float(stats.ttest_1samp(ym, W_pk).pvalue)
VV["validacion_mg1"] = dict(Wq_pk=Wq_pk, W_pk=W_pk, W_sim=stm["media"], li=stm["li"], ls=stm["ls"], p=pm, contiene=bool(stm["li"] <= W_pk <= stm["ls"]))
# (c) modelo del laboratorio vs aproximación de Kingman (G/G/1)
ca2 = (2*(PROB*LLEG**2).sum() - MEDIA_LLEG**2)/MEDIA_LLEG**2; cs2 = (ES2 - MEDIA_SERV**2)/MEDIA_SERV**2
Wq_king = RHO/(1-RHO)*(ca2+cs2)/2*MEDIA_SERV
VV["kingman"] = dict(Wq=Wq_king, ca2=ca2, cs2=cs2, Wq_sim=float(Wq_s.mean()))
print(f"\nM/G/1 (Poisson): P-K W = {W_pk:.2f} | simulado {stm['media']:.2f} IC [{stm['li']:.2f}, {stm['ls']:.2f}] p = {pm:.3f}")
print(f"Modelo del laboratorio: Kingman Wq ≈ {Wq_king:.2f} | simulado Wq = {Wq_s.mean():.2f}")
RES["vv"] = VV

# ---------- Gráficas V&V ----------
fig, ax = plt.subplots(figsize=(12, 6.2)); ax.set_xlim(0, 12); ax.set_ylim(0, 6.4); ax.axis("off"); ax.grid(False)
def caja(x, y, w, h, txt, col, tc="white", fs=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.12", fc=col, ec="none"))
    ax.text(x+w/2, y+h/2, txt, ha="center", va="center", color=tc, fontsize=fs, fontweight="bold")
def flecha(x1, y1, x2, y2, col=C["negro"], ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14, color=col, lw=1.6, ls=ls))
def ruta(pts, col, txt, tx, ty):
    ax.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]], color=col, lw=1.5, ls="--")
    flecha(*pts[-2], *pts[-1], col=col, ls="--"); ax.text(tx, ty, txt, fontsize=8, color=col, ha="center")
# Fila superior: construcción del modelo y verificación
caja(0.3, 4.4, 2.5, 1.2, "1. Problema\ncajeros M/M/1\n4 tipos de usuario", C["gris"])
caja(3.2, 4.4, 2.5, 1.2, "2. Modelo conceptual\nsupuestos y parámetros", C["azul"])
caja(6.1, 4.4, 2.5, 1.2, "3. Modelo computacional\nLindley + eventos", C["azul"])
caja(9.0, 4.4, 2.8, 1.2, "VERIFICACIÓN\neventos = Lindley · χ² · KS\ncasos extremos · reproducib.", C["rojo"], fs=8)
for x1, x2 in ((2.8, 3.2), (5.7, 6.1), (8.6, 9.0)): flecha(x1, 5.0, x2, 5.0)
ruta([(10.4, 5.6), (10.4, 6.25), (7.35, 6.25), (7.35, 5.6)], C["rojo"], "", 0, 0); ax.text(8.9, 6.3, "No → corregir el código", fontsize=8, color=C["rojo"], ha="center", va="bottom")
# Fila inferior: calibración, validación, resultado
flecha(10.4, 4.4, 10.4, 3.0, C["verde"]); ax.text(10.55, 3.65, "Sí", fontsize=9, color=C["verde"], fontweight="bold")
caja(9.0, 1.8, 2.8, 1.2, "CALIBRACIÓN\nmomentos vs enunciado\ncorte d · longitud · réplicas", C["naranja"], tc=C["negro"], fs=8)
caja(5.3, 1.8, 2.9, 1.2, "VALIDACIÓN\nM/M/1 exacta · P-K · Kingman\nIC 95 % y prueba t", C["verde"], fs=8)
caja(1.5, 1.8, 2.9, 1.2, "Modelo validado\nPuntos 1 a 5", C["azul"])
flecha(9.0, 2.4, 8.2, 2.4); flecha(5.3, 2.4, 4.4, 2.4)
ax.text(4.85, 2.62, "Sí", fontsize=9, color=C["verde"], fontweight="bold")
ruta([(6.75, 1.8), (6.75, 0.35), (0.15, 0.35), (0.15, 3.9), (1.55, 3.9), (1.55, 4.4)], C["rojo"], "No → revisar modelo y supuestos", 3.4, 0.42)
ax.set_title("Proceso de verificación, calibración y validación del modelo", fontsize=12)
fig.tight_layout(); fig.savefig("fig/f6_vv_flujo.png"); plt.show()

fig, ax = plt.subplots(1, 2, figsize=(12, 4.3)); vv_ok = valdf[valdf["W_teo"] != np.inf]
x = np.arange(len(vv_ok)); w = .38
ax[0].bar(x-w/2, vv_ok["W_teo"], w, color=C["gris"], label="Teoría M/M/1: W = 1/(μ-λ)")
ax[0].bar(x+w/2, vv_ok["W_sim"], w, yerr=[vv_ok["W_sim"]-vv_ok["W_li"], vv_ok["W_ls"]-vv_ok["W_sim"]], color=C["azul"], capsize=5, label="Simulación (IC 95 %)")
ax[0].set_xticks(x, vv_ok["Tipo"]); ax[0].set_ylabel("W (min)"); ax[0].set_title("Validación: simulación vs teoría por tipo"); ax[0].legend(fontsize=8)
ns_ = [1000, 5000, 20000, 60000]; ax[1].plot(ns_, crec, "o-", color=C["rojo"], label="Simulado (tipo Normal, ρ=1)")
ax[1].plot(ns_, [crec[0]*np.sqrt(n/ns_[0]) for n in ns_], "--", color=C["gris"], label="Referencia ∝ √n")
ax[1].set_xscale("log"); ax[1].set_xlabel("Usuarios atendidos n"); ax[1].set_ylabel("Wq medio (min)"); ax[1].set_title("Caso extremo: ρ = 1 no tiene estado estable"); ax[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig("fig/f7_validacion.png"); plt.show()