"""Metabolic pathways and bioenergetic bookkeeping.

Step lists are teaching summaries, not atom-mapped pathways. The helpers return
the net ATP/NADH/FADH2/CO2 balances for glycolysis, the Krebs cycle, oxidative
phosphorylation, bacteriorhodopsin and the Calvin cycle.

    python3 core/metabolism.py
"""

from __future__ import annotations

import argparse

GAS_R = 8.314462618
FARADAY = 96485.33212


class MetabolismError(ValueError):
    """Invalid metabolite or energy input."""


GLYCOLYSIS = (
    ('hexokinase', 'glucose + ATP -> G6P + ADP', 0),
    ('phosphoglucose isomerase', 'G6P -> F6P', 0),
    ('phosphofructokinase', 'F6P + ATP -> F1,6BP + ADP', 0),
    ('aldolase', 'F1,6BP -> DHAP + G3P', 0),
    ('triose phosphate isomerase', 'DHAP -> G3P', 0),
    ('GAPDH', '2 G3P + 2 NAD+ + 2 Pi -> 2 1,3BPG + 2 NADH', 0),
    ('phosphoglycerate kinase', '2 1,3BPG + 2 ADP -> 2 3PG + 2 ATP', 2),
    ('phosphoglycerate mutase', '2 3PG -> 2 2PG', 0),
    ('enolase', '2 2PG -> 2 PEP + 2 H2O', 0),
    ('pyruvate kinase', '2 PEP + 2 ADP -> 2 pyruvate + 2 ATP', 2),
)

LINK_REACTION = (
    ('pyruvate dehydrogenase', '2 pyruvate + 2 CoA + 2 NAD+ -> 2 acetyl-CoA + 2 NADH + 2 CO2', 2, 2),
)

KREBS = (
    ('citrate synthase', 'acetyl-CoA + OAA + H2O -> citrate + CoA', 0, 0),
    ('aconitase', 'citrate -> isocitrate', 0, 0),
    ('isocitrate dehydrogenase', 'isocitrate + NAD+ -> alpha-KG + NADH + CO2', 1, 0),
    ('alpha-KG dehydrogenase', 'alpha-KG + NAD+ + CoA -> succinyl-CoA + NADH + CO2', 1, 0),
    ('succinyl-CoA synthetase', 'succinyl-CoA + GDP + Pi -> succinate + GTP + CoA', 0, 1),
    ('succinate dehydrogenase', 'succinate + FAD -> fumarate + FADH2', 0, 0),
    ('fumarase', 'fumarate + H2O -> malate', 0, 0),
    ('malate dehydrogenase', 'malate + NAD+ -> OAA + NADH', 1, 0),
)

RESPIRATORY_CHAIN = (
    ('complex I', 'NADH -> NAD+ + 4H+ pumped', 4),
    ('complex II', 'FADH2 -> FAD + no proton pumping', 0),
    ('complex III', 'Q-cycle -> 4H+ pumped', 4),
    ('complex IV', 'O2 + 4H+ + 4e- -> 2H2O, 2H+ pumped', 2),
)

CALVIN = (
    ('carboxylation', '3 CO2 + 3 RuBP -> 6 3PG', 0, 0),
    ('reduction', '6 3PG + 6 ATP + 6 NADPH -> 6 G3P', 6, 6),
    ('regeneration', '5 G3P + 3 ATP -> 3 RuBP', 3, 0),
)


def glycolysis(glucose_mol: float = 1.0) -> dict:
    if glucose_mol < 0:
        raise MetabolismError('glucose amount must be non-negative')
    return {
        'glucose': glucose_mol,
        'steps': len(GLYCOLYSIS),
        'atp_consumed': 2 * glucose_mol,
        'atp_produced': 4 * glucose_mol,
        'net_atp': 2 * glucose_mol,
        'nadh': 2 * glucose_mol,
        'pyruvate': 2 * glucose_mol,
    }


def krebs(acetyl_coa_mol: float = 1.0) -> dict:
    if acetyl_coa_mol < 0:
        raise MetabolismError('acetyl-CoA amount must be non-negative')
    return {
        'acetyl_coa': acetyl_coa_mol,
        'steps': len(KREBS),
        'nadh': 3 * acetyl_coa_mol,
        'fadh2': 1 * acetyl_coa_mol,
        'gtp': 1 * acetyl_coa_mol,
        'co2': 2 * acetyl_coa_mol,
    }


def oxidative_phosphorylation(nadh: float, fadh2: float,
                              p_o_nadh: float = 2.5,
                              p_o_fadh2: float = 1.5) -> dict:
    if min(nadh, fadh2) < 0 or p_o_nadh < 0 or p_o_fadh2 < 0:
        raise MetabolismError('carrier amounts and P/O ratios must be non-negative')
    from_nadh = nadh * p_o_nadh
    from_fadh2 = fadh2 * p_o_fadh2
    return {
        'atp_from_nadh': from_nadh,
        'atp_from_fadh2': from_fadh2,
        'total_atp': from_nadh + from_fadh2,
        'protons_pumped': nadh * 10 + fadh2 * 6,
    }


def atp_yield(glucose_mol: float = 1.0, shuttle: str = 'malate_aspartate') -> dict:
    if shuttle not in {'malate_aspartate', 'glycerol_phosphate'}:
        raise MetabolismError(f'unknown shuttle: {shuttle}')
    glycolytic = glycolysis(glucose_mol)
    krebs_total = krebs(2 * glucose_mol)
    link_nadh = 2 * glucose_mol
    link_co2 = 2 * glucose_mol
    cytoplasmic_nadh = glycolytic['nadh']
    mitochondrial_nadh = krebs_total['nadh'] + link_nadh
    oxidative = oxidative_phosphorylation(mitochondrial_nadh, krebs_total['fadh2'])
    cytoplasmic_atp = (
        cytoplasmic_nadh * 1.5 if shuttle == 'glycerol_phosphate'
        else cytoplasmic_nadh * 2.5
    )
    substrate_level = glycolytic['net_atp'] + krebs_total['gtp']
    total = substrate_level + oxidative['total_atp'] + cytoplasmic_atp
    return {
        'glucose': glucose_mol,
        'shuttle': shuttle,
        'substrate_level_atp': substrate_level,
        'oxidative_atp': oxidative['total_atp'],
        'cytoplasmic_nadh_atp': cytoplasmic_atp,
        'shuttle_cost': 2 * glucose_mol if shuttle == 'glycerol_phosphate' else 0,
        'total_atp': total,
        'nadh': mitochondrial_nadh + cytoplasmic_nadh,
        'fadh2': krebs_total['fadh2'],
        'co2': krebs_total['co2'] + link_co2,
        'link_nadh': link_nadh,
    }


def calvin(glucose_mol: float = 1.0) -> dict:
    if glucose_mol < 0:
        raise MetabolismError('glucose amount must be non-negative')
    return {
        'glucose': glucose_mol,
        'co2': 6 * glucose_mol,
        'atp': 18 * glucose_mol,
        'nadph': 12 * glucose_mol,
        'g3p': 2 * glucose_mol,
        'steps': len(CALVIN),
    }


def bacteriorhodopsin(photons: float, protons_per_photon: float = 1.0) -> dict:
    if photons < 0 or protons_per_photon < 0:
        raise MetabolismError('photon count and pumping ratio must be non-negative')
    protons = photons * protons_per_photon
    return {
        'photons': photons,
        'protons_pumped': protons,
        'atp_equivalent': protons / 4.0,
    }


def proton_motive_force(delta_ph: float, membrane_potential_mv: float,
                        temperature_k: float = 298.15) -> float:
    """Δp in volts: Δψ − (2.303 RT/F)·ΔpH (inside negative convention)."""
    if temperature_k <= 0:
        raise MetabolismError('temperature must be positive')
    return membrane_potential_mv / 1000.0 - (2.303 * GAS_R * temperature_k / FARADAY) * delta_ph


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print('glycolysis:', glycolysis())
    print('Krebs per acetyl-CoA:', krebs())
    print('ATP per glucose (malate-aspartate):', atp_yield())
    print('ATP per glucose (glycerol phosphate):', atp_yield(shuttle='glycerol_phosphate'))
    print('Calvin per glucose:', calvin())
    print('bacteriorhodopsin, 10 photons:', bacteriorhodopsin(10))
    print('PMF at ΔpH=1, Δψ=-70 mV:', proton_motive_force(1.0, -70.0), 'V')


if __name__ == '__main__':
    main()
