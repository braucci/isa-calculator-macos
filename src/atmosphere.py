"""
atmosphere.py - Modello International Standard Atmosphere (ISO 2533).

Implementa il modello di atmosfera standard fino al limite superiore della
bassa stratosfera (h <= 20 000 m), che copre la totalita' delle applicazioni
di meccanica del volo atmosferico nel campo dell'aviazione civile e
della maggior parte di quella militare.

Riferimenti normativi:
    - ISO 2533:1975 "Standard Atmosphere"
    - ICAO Doc 7488/3, "Manual of the ICAO Standard Atmosphere"

Riferimenti didattici:
    - Anderson, "Introduction to Flight", McGraw-Hill, App. A
    - Della Vecchia, dispense Meccanica del Volo, Univ. Vanvitelli

Il modulo e' indipendente dall'interfaccia grafica: puo' essere usato
come libreria Python in notebook, script batch o altri progetti.

Esempio di uso come libreria:

    from atmosphere import compute, profile

    s = compute(8000.0)
    print(f"A 8 km: T={s.temperature:.2f} K, p={s.pressure:.1f} Pa")

    # profilo per plotting
    states = profile(0.0, 20000.0, n=401)
"""
from __future__ import annotations

from dataclasses import dataclass
from math import exp, sqrt

# ---------------------------------------------------------------------------
# Costanti fisiche del modello ISA (ISO 2533)
# ---------------------------------------------------------------------------
G0:   float = 9.80665           # accelerazione di gravita' al SL  [m/s^2]
R:    float = 287.05287         # costante specifica aria secca    [J/(kg.K)]
GAMMA: float = 1.4              # rapporto cp/cv per aria secca    [-]

# Sea Level (SL)
T0:   float = 288.15            # temperatura al SL                [K]
P0:   float = 101325.0          # pressione al SL                  [Pa]
RHO0: float = 1.225             # densita' al SL                   [kg/m^3]

# Troposfera
LAPSE_RATE: float = -0.0065     # gradiente termico (a = -T_h)     [K/m]

# Tropopausa
H_TP: float = 11000.0           # quota tropopausa                 [m]
T_TP: float = 216.65            # temperatura tropopausa           [K]

# Limite di validita' del modello qui implementato
H_MAX: float = 20000.0          # [m]

# Sutherland (viscosita' dinamica aria)
MU_REF: float = 1.716e-5        # [Pa.s]
T_REF:  float = 273.15          # [K]
S_SUTH: float = 110.4           # [K]


@dataclass(frozen=True)
class AtmosphericState:
    """Stato termofluidodinamico dell'atmosfera ad una quota assegnata.

    Le grandezze sono espresse nel Sistema Internazionale (SI).
    L'oggetto e' immutabile (frozen=True): garantisce che lo stato
    calcolato non possa essere alterato accidentalmente a valle.
    """
    altitude:        float  # h          [m]
    temperature:     float  # T          [K]
    pressure:        float  # p          [Pa]
    density:         float  # rho        [kg/m^3]
    density_ratio:   float  # sigma=rho/rho0  [-]
    sound_speed:     float  # a          [m/s]
    dyn_viscosity:   float  # mu         [Pa.s]

    # Conversioni didattiche di servizio
    @property
    def temperature_celsius(self) -> float:
        return self.temperature - 273.15

    @property
    def pressure_kpa(self) -> float:
        return self.pressure * 1e-3

    @property
    def pressure_ratio(self) -> float:
        """delta = p/p0, rapporto di pressione [-]."""
        return self.pressure / P0

    @property
    def temperature_ratio(self) -> float:
        """theta = T/T0, rapporto di temperatura [-]."""
        return self.temperature / T0


def _troposphere(h: float) -> tuple[float, float, float]:
    """T, p, rho in troposfera (0 <= h <= 11 000 m).

    Equazioni politropiche derivate dall'integrazione di
        dp/p = -g0 / (R T(h)) dh
    con T(h) = T0 + a h, a = LAPSE_RATE.
    """
    T = T0 + LAPSE_RATE * h
    # esponente n = -g0 / (a * R)
    exponent = -G0 / (LAPSE_RATE * R)
    p   = P0   * (T / T0) ** exponent
    rho = RHO0 * (T / T0) ** (exponent - 1.0)
    return T, p, rho


def _stratosphere(h: float) -> tuple[float, float, float]:
    """T, p, rho in bassa stratosfera isoterma (11 000 < h <= 20 000 m).

    Regione isoterma: T = T_TP costante; pressione e densita' decadono
    esponenzialmente con il fattore exp(-g0(h-h_TP)/(R T_TP)).
    """
    # Aggancio alla tropopausa: prima calcolo le proprieta' a 11 km
    _, p_tp, rho_tp = _troposphere(H_TP)
    T = T_TP
    factor = exp(-G0 * (h - H_TP) / (R * T_TP))
    p   = p_tp   * factor
    rho = rho_tp * factor
    return T, p, rho


def sutherland_viscosity(T: float) -> float:
    """Viscosita' dinamica dell'aria secondo la legge di Sutherland.

        mu(T) = mu_ref (T/T_ref)^(3/2) (T_ref + S)/(T + S)

    Valida per aria secca tra ~100 K e ~1900 K, ampiamente sufficiente
    per il dominio ISA fino a 20 km (T varia tra 216.65 e 288.15 K).
    """
    return MU_REF * (T / T_REF) ** 1.5 * (T_REF + S_SUTH) / (T + S_SUTH)


def compute(h: float) -> AtmosphericState:
    """Calcola lo stato ISA alla quota geopotenziale h [m].

    Parameters
    ----------
    h : float
        Quota geopotenziale in metri. Dominio di validita': 0 <= h <= 20 000.

    Returns
    -------
    AtmosphericState

    Raises
    ------
    ValueError
        Se h e' fuori dal dominio di validita' del modello qui implementato.
    """
    if not (0.0 <= h <= H_MAX):
        raise ValueError(
            f"Quota fuori dominio: h={h} m. Ammesso 0 <= h <= {H_MAX} m."
        )

    if h <= H_TP:
        T, p, rho = _troposphere(h)
    else:
        T, p, rho = _stratosphere(h)

    a  = sqrt(GAMMA * R * T)
    mu = sutherland_viscosity(T)

    return AtmosphericState(
        altitude       = h,
        temperature    = T,
        pressure       = p,
        density        = rho,
        density_ratio  = rho / RHO0,
        sound_speed    = a,
        dyn_viscosity  = mu,
    )


def profile(h_min: float = 0.0,
            h_max: float = H_MAX,
            n: int = 401) -> list[AtmosphericState]:
    """Restituisce il profilo ISA su n punti equispaziati in [h_min, h_max].

    Utile per il plotting delle curve T(h), p(h), rho(h).

    Parameters
    ----------
    h_min, h_max : float
        Estremi (inclusi) dell'intervallo di quote.
    n : int
        Numero di punti (>= 2).
    """
    if n < 2:
        raise ValueError("n deve essere >= 2")
    step = (h_max - h_min) / (n - 1)
    return [compute(h_min + i * step) for i in range(n)]
