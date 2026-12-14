import numpy as np
from mbtrack2 import (BeamLoadingEquilibrium, BunchByBunchFB, CavityResonator,
                      FIRFilter)
from mbtrack2.impedance.wakefield import WakeField
from mbtrack2.impedance.csr import FreeSpaceCSR, ParallelPlatesCSR
from mbtrack2.tracking import (RFCavity, WakePotential, DirectFeedback)
import os
os.environ["PYTHONPATH"] += os.pathsep + "/home/dockeruser/facilities_mbtrack2"
from facilities_mbtrack2.SOLEIL.IMPEDANCE_MODEL.load import load_soleil_wf
from facilities_mbtrack2.SOLEIL_II.IMPEDANCE_MODEL.load import load_soleil_ii_wf
def setup_wakes(ring, id_state, include_Zlong, n_bin, wake_types='Wydip',
                csr_flag=False):
    wakemodel = load_soleil_ii_wf(f'wf_CP1_IDgap_{id_state}_varyNEG_True', ring)
    wakemodels = []
    for wake_type in wake_types:
        if wake_type == 'Wydip':
            wakemodels.append(wakemodel.Wydip)
        elif wake_type == 'Wxdip':
            wakemodels.append(wakemodel.Wxdip)
        elif wake_type == 'Wxquad':
            wakemodels.append(wakemodel.Wxquad)
        elif wake_type == 'Wyquad':
            wakemodels.append(wakemodel.Wyquad)
        elif wake_type == 'Wcsr':
            try:
                wakemodels.append(wakemodel.Wcsr)
            except:
                print("No CSR in the wake model")
        else:
            raise ValueError(f"Unknown wake type: {wake_type}")

    csr = []
    csr_long = []
    if csr_flag:
        try:
            wakemodels.append(wakemodel.Wcsr)
        except:
            print(f"No CSR found in the model. Including CSR wakes from \
                    analytical model.")
        f = np.linspace(1, 100e9, 10)
        sampling = 1e-14
        t = np.arange(-100*ring.sigma_0, 100*ring.sigma_0, sampling)
        # CSR bending radius, shielding gap and corresponding length
        # based on MAC08 presentation of A. Gamelin
        csr_parameters = [(10.74, 8e-3, 40*0.44),
                          (12.80, 8e-3, 64*0.88),
                          (12.68, 4e-3, 12*0.87) ]
        for (R, h, L) in csr_parameters:
            csr.append(FreeSpaceCSR(time=t, frequency=f, length=L,
                                       radius=R, ring=ring))
            csr_long.append(ParallelPlatesCSR(time=t, frequency=f, length=L,
                                            radius=R, distance=h,
                                            ring=ring))

    wakefield_tr = WakePotential(ring,
                                 wakefield=WakeField(
                                 wakemodels),
                                 n_bin=n_bin)
    wakefield_long = WakePotential(ring,
                                   wakefield=WakeField([wakemodel.Wlong]),
                                   n_bin=n_bin)
    if csr_flag:
        wlong_csr = sum([c.Wlong for c in csr_long])
        wcsr_csr = sum([c.Wcsr for c in csr])
        wakefield_csr = WakePotential(ring,
                                      wakefield=WakeField([wlong_csr, wcsr_csr]),
                                      n_bin=n_bin)
    else:
        wakefield_csr = None
    return wakefield_tr, wakefield_long, wakemodel, wakefield_csr

def setup_wakes_soleil(ring, id_state, include_Zlong, n_bin, wake_types='Wydip',
                csr_flag=False):
    wakemodel = load_soleil_wf(f'wf_{id_state}_ID_new_formula_final', ring)
    wakemodels = []
    for wake_type in wake_types:
        if wake_type == 'Wydip':
            wakemodels.append(wakemodel.Wydip)
        elif wake_type == 'Wxdip':
            wakemodels.append(wakemodel.Wxdip)
        elif wake_type == 'Wxquad':
            wakemodels.append(wakemodel.Wxquad)
        elif wake_type == 'Wyquad':
            wakemodels.append(wakemodel.Wyquad)
        elif wake_type == 'Wcsr':
            try:
                wakemodels.append(wakemodel.Wcsr)
            except:
                print("No CSR in the wake model")
        else:
            raise ValueError(f"Unknown wake type: {wake_type}")

    csr = []
    csr_long = []
    if csr_flag:
        try:
            wakemodels.append(wakemodel.Wcsr)
        except:
            print(f"No CSR found in the model. Including CSR wakes from \
                    analytical model.")
        f = np.linspace(1, 100e9, 10)
        sampling = 1e-13
        t = np.arange(-100*ring.sigma_0, 100*ring.sigma_0, sampling)
        # CSR bending radius, shielding gap and corresponding length
        # based on MAC08 presentation of A. Gamelin
        R, h, L =  1.05243/0.1963495, 0.0125, 32*1.05243
        csr.append(FreeSpaceCSR(time=t, frequency=f, length=L,
                                radius=R, ring=ring))
        csr_long.append(ParallelPlatesCSR(time=t, frequency=f, length=L,
                                          radius=R, distance=h,
                                          ring=ring))

    wakefield_tr = WakePotential(ring,
                                 wakefield=WakeField(
                                 wakemodels),
                                 n_bin=n_bin)
    wakefield_long = WakePotential(ring,
                                   wakefield=WakeField([wakemodel.Wlong]),
                                   n_bin=n_bin)
    if csr_flag:
        wlong_csr = sum([c.Wlong for c in csr_long])
        wcsr_csr = sum([c.Wcsr for c in csr])
        wakefield_csr = WakePotential(ring,
                                      wakefield=WakeField([wlong_csr, wcsr_csr]),
                                      n_bin=n_bin)
    # else:
    # wakefield_csr = None
    return wakefield_tr, wakefield_long, wakemodel, wakefield_csr


def setup_bunch_by_bunch_feedback(
    ring,
    feedback_tau,
    feedback_phase=-90,
):
    turn_delay = 1
    tap_number = 7

    def setup_plane(plane, tune):
        fir_filter = FIRFilter(
            tune=tune % 1,
            gain=2 / feedback_tau,
            phase=feedback_phase,
            tap_number=tap_number,
            turn_delay=turn_delay,
        )
        fir_filter.get_fir_nakamura(order=0)
        return BunchByBunchFB(
            ring=ring,
            plane=plane,
            coef=fir_filter.coefs,
            turn_delay=turn_delay,
        )

    return (
        setup_plane("x", ring.tune[0]),
        setup_plane("y", ring.tune[1]),
    )


def get_active_cavity_params(ring, I0=0.2):
    xi = 1.027 if I0==0.2 else 1.18
    Vc = 1.7e6
    
    
    HC = CavityResonator(ring,
                         m=4,
                         Rs=30 * 31e3,
                         Q=31e3,
                         QL=31e3,
                         detune=1e6,
                         Ncav=2)
    HC.Vg = 0
    HC.theta_g = 0
    
    HC_det = I0 * HC.Rs / HC.Q * ring.f1 / Vc * HC.m**2 / xi
    HC.detune = HC_det
    
    delta = HC.Vb(I0) * np.cos(HC.psi)
    
    MC = CavityResonator(ring,
                         m=1,
                         Rs=5e6,
                         Q=35.7e3,
                         QL=6e3,
                         detune=1e6,
                         Ncav=4)
    MC.Vc = Vc
    MC.theta = np.arccos((ring.U0 + delta) / MC.Vc)
    MC.set_optimal_detune(I0)
    MC.set_generator(I0)
    
    BLE = BeamLoadingEquilibrium(ring, [MC, HC], I0, auto_set_MC_theta=True)
    BLE.beam_equilibrium(CM=True, plot=False)
    print(BLE.std_rho() / 3e8 * 1e12)
    
    print("Form factors", BLE.F, BLE.PHI)
    
    for i, cavity in enumerate([MC, HC]):
        Vc_phasor = -1 * cavity.Vb(I0) * BLE.F[i] * np.exp(1j * (
            cavity.psi - BLE.PHI[i])) + cavity.Vg * np.exp(1j * cavity.theta_g)
        cavity.Vc = np.abs(Vc_phasor)
        cavity.theta = np.angle(Vc_phasor)
    
    return MC.Vc, MC.theta, HC.Vc, HC.theta


def setup_rf(ring, harmonic_cavity, Vc, n_bunches, bunch_current):
    if harmonic_cavity:
        I0 = n_bunches * bunch_current
        V_main, theta_main, V_harmonic, theta_harmonic = get_active_cavity_params(ring, I0)
        main_rf = RFCavity(ring, m=1, Vc=V_main, theta=theta_main)
        harmonic_rf = RFCavity(ring,
                               m=4,
                               Vc=V_harmonic,
                               theta=theta_harmonic)
    else:
        main_rf = RFCavity(ring, m=1, Vc=Vc, theta=np.arccos(ring.U0 / Vc))
        harmonic_rf = None
    return main_rf, harmonic_rf


def setup_dual_rf(ring, beam, harmonic_cavity, total_current, wakemodel,
                  hc_detune=None):
    """Set up the main and (optionally) active harmonic cavities.

    ``hc_detune`` is the harmonic-cavity detuning in Hz. If None, it is set
    from the total current so that the bunch-lengthening ratio equals
    ``xi_start``.
    """
    Vc = 1.7e6
    if harmonic_cavity:
        Itot = total_current
        MC_det = -35e3
        xi_start = 1.18
    
        # DFB Settings
        fb_gain = [0.01, 1000]  # fb Gain for IQ components of Vc
        fb_sample_num = (
            208  # 2*2*2*2*3*3*3, mean Vc value of this number is used for Vg control
        )
        fb_every = 208  # 192ns (assumption),corresponding to process speed of the Feedback system
        fb_delay = 704  # int(2e-6/ring.T1)
        directFB_gain = 0.2
        directFB_phaseShift = 0 / 180 * np.pi

        rf = CavityResonator(ring,
                             m=1,
                             Rs=5e6,
                             Q=35.7e3,
                             QL=6e3,
                             detune=MC_det,
                             Ncav=4)
        
        hrf = CavityResonator(ring,
                              m=4,
                              Rs=30*31e3,
                              Q=31e3,
                              QL=31e3,
                              detune=1e6,
                              Ncav=2)
        hrf.Vg = 0
        hrf.theta_g = 0

        if hc_detune is None:
            hrf.detune = (Itot * hrf.Rs / hrf.Q * ring.f1 / Vc * hrf.m**2
                          / xi_start)
        else:
            hrf.detune = float(hc_detune)
        print(f"Harmonic cavity detuning: {hrf.detune:.6g} Hz, "
              f"tuning angle: {np.rad2deg(hrf.psi):.4g} deg")
    
        delta = 0
        delta += hrf.Vb(Itot) * np.cos(hrf.psi)
    
        rf.Vc = Vc
        rf.theta = np.arccos((ring.U0 + delta) / Vc)
        rf.set_optimal_detune(Itot)
        rf.set_generator(Itot)
    
        dfb = DirectFeedback(
            ring=ring,
            cav_res=rf,
            gain=fb_gain,
            sample_num=fb_sample_num,
            every=fb_every,
            delay=fb_delay,
            DFB_gain=directFB_gain,
            DFB_phase_shift=directFB_phaseShift,
        )
        rf.feedback.append(dfb)
        rf.init_phasor(beam)
        hrf.init_phasor(beam)
    else:
        rf = RFCavity(ring, m=1, Vc=Vc, theta=np.arccos(ring.U0 / Vc))
        hrf = None
    return rf, hrf
