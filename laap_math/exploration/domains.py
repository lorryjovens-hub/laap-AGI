from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
class Domain(str,Enum):
    MATHEMATICS="mathematics"; PHYSICS="physics"; CHEMISTRY="chemistry"; BIOLOGY="biology"; COMPUTER_SCIENCE="computer_science"; ASTRONOMY="astronomy"; EARTH_SCIENCE="earth_science"; MATERIALS="materials_science"; NEUROSCIENCE="neuroscience"; COGNITIVE_SCIENCE="cognitive_science"; ENGINEERING="engineering"; ECONOMICS="economics"; SOCIAL_SCIENCE="social_science"; MEDICINE="medicine"; CLIMATE="climate_science"; LINGUISTICS="linguistics"
@dataclass(frozen=True)
class DomainProfile:
    domain:Domain
    description:str
    methods:tuple[str,...]
    inputs:tuple[str,...]
    outputs:tuple[str,...]
    dependencies:tuple[Domain,...]
DOMAIN_PROFILES={
 Domain.MATHEMATICS:DomainProfile(Domain.MATHEMATICS,"formal and computational structures",("proof","symbolic reasoning","simulation"),("theorem","conjecture","structure"),("proof","theorem","algorithm"),()),
 Domain.PHYSICS:DomainProfile(Domain.PHYSICS,"laws and models of physical systems",("simulation","derivation","measurement"),("observation","equation","experiment"),("model","prediction","measurement"),(Domain.MATHEMATICS,)),
 Domain.CHEMISTRY:DomainProfile(Domain.CHEMISTRY,"molecular and material transformations",("reaction","simulation","spectroscopy"),("molecule","spectrum","experiment"),("reaction","material","property"),(Domain.PHYSICS,Domain.MATHEMATICS)),
 Domain.BIOLOGY:DomainProfile(Domain.BIOLOGY,"living systems and evolution",("sequence","imaging","experiment"),("genome","phenotype","observation"),("mechanism","prediction","experiment"),(Domain.CHEMISTRY,Domain.MATHEMATICS)),
 Domain.COMPUTER_SCIENCE:DomainProfile(Domain.COMPUTER_SCIENCE,"computation and information",("algorithm","benchmark","formal verification"),("program","dataset","problem"),("algorithm","system","benchmark"),(Domain.MATHEMATICS,)),
 Domain.ASTRONOMY:DomainProfile(Domain.ASTRONOMY,"celestial and cosmological systems",("observation","simulation","inference"),("survey","spectrum","simulation"),("catalog","model","prediction"),(Domain.PHYSICS,Domain.MATHEMATICS)),
 Domain.EARTH_SCIENCE:DomainProfile(Domain.EARTH_SCIENCE,"Earth systems and geophysical processes",("remote sensing","simulation","field study"),("sensor","map","sample"),("model","forecast","observation"),(Domain.PHYSICS,Domain.CHEMISTRY)),
 Domain.MATERIALS:DomainProfile(Domain.MATERIALS,"structure-property relationships in materials",("simulation","characterization","synthesis"),("structure","sample","measurement"),("material","property","design"),(Domain.CHEMISTRY,Domain.PHYSICS)),
 Domain.NEUROSCIENCE:DomainProfile(Domain.NEUROSCIENCE,"neural systems and computation",("imaging","recording","modeling"),("signal","image","behavior"),("mechanism","model","prediction"),(Domain.BIOLOGY,Domain.COGNITIVE_SCIENCE)),
 Domain.COGNITIVE_SCIENCE:DomainProfile(Domain.COGNITIVE_SCIENCE,"mind, behavior and intelligence",("experiment","modeling","behavioral analysis"),("behavior","language","task"),("model","prediction","theory"),(Domain.NEUROSCIENCE,Domain.LINGUISTICS)),
 Domain.ENGINEERING:DomainProfile(Domain.ENGINEERING,"designed systems and technology",("design","simulation","testing"),("specification","model","measurement"),("prototype","system","performance"),(Domain.MATHEMATICS,Domain.PHYSICS,Domain.COMPUTER_SCIENCE)),
 Domain.ECONOMICS:DomainProfile(Domain.ECONOMICS,"economic systems and decision models",("causal inference","econometrics","simulation"),("time series","market","policy"),("forecast","causal model","policy"),(Domain.MATHEMATICS,Domain.SOCIAL_SCIENCE)),
 Domain.SOCIAL_SCIENCE:DomainProfile(Domain.SOCIAL_SCIENCE,"social systems and collective behavior",("survey","causal inference","network analysis"),("survey","network","observation"),("model","causal estimate","forecast"),(Domain.STATISTICS,) if False else (Domain.MATHEMATICS,)),
 Domain.MEDICINE:DomainProfile(Domain.MEDICINE,"health, disease and intervention",("clinical analysis","imaging","trial"),("patient data","image","biomarker"),("diagnosis support","risk model","trial"),(Domain.BIOLOGY,Domain.CHEMISTRY,Domain.MATHEMATICS)),
 Domain.CLIMATE:DomainProfile(Domain.CLIMATE,"coupled climate and Earth systems",("simulation","remote sensing","data assimilation"),("weather","ocean","land"),("forecast","scenario","attribution"),(Domain.EARTH_SCIENCE,Domain.PHYSICS)),
 Domain.LINGUISTICS:DomainProfile(Domain.LINGUISTICS,"language structure and use",("corpus analysis","formal grammar","behavioral experiment"),("text","speech","conversation"),("grammar","model","prediction"),(Domain.COGNITIVE_SCIENCE,Domain.MATHEMATICS)),
}
def all_profiles()->list[DomainProfile]: return list(DOMAIN_PROFILES.values())
