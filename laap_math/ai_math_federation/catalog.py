from .models import AIResearchSource, AIResearchArtifact, VerificationLevel
DEFAULT_AI_MATH_SOURCES=(
 AIResearchSource("openai-math","OpenAI","OpenAI Mathematics Research Catalog","https://github.com/openai/math","repository-public","main"),
 AIResearchSource("anthropic-formal-math","Anthropic","Anthropic Formal Math","https://github.com/anthropics/formal-math","Apache-2.0","main"),
 AIResearchSource("anthropic-zeta23","Anthropic","Zeta23 Lean formalization","https://github.com/anthropics/zeta-23-lean","Apache-2.0","main"),
 AIResearchSource("rh-claude-lean","Levent-Alpoge-Claude","RH/GRH Lean artifact mirror","https://github.com/CocoSgt/riemann-hypothesis-lean",None,"main"),
)
DEFAULT_AI_MATH_ARTIFACTS=(
 AIResearchArtifact("claude-rh-grh-20261120","rh-claude-lean","Riemann Hypothesis and Generalized Riemann Hypothesis for Dirichlet L-functions","https://github.com/CocoSgt/riemann-hypothesis-lean","number_theory","Claude + Levent Alpöge","claimed",VerificationLevel.INDEPENDENTLY_CHECKED,tags=("RH","GRH","Dirichlet L-functions","Lean")),
 AIResearchArtifact("claude-zeta-672-20260810","anthropic-zeta23","More than two thirds of the zeros of the Riemann zeta function lie on the critical line","https://github.com/anthropics/zeta-23-lean","analytic_number_theory","Claude","confirmed",VerificationLevel.MACHINE_CHECKED,formal_url="https://github.com/anthropics/zeta-23-lean",tags=("Riemann zeta","67.2%","critical line")),
 AIResearchArtifact("claude-flt-20260904","anthropic-formal-math","Formalizing Fermat's Last Theorem","https://github.com/anthropics/formal-math","number_theory","Claude","confirmed",VerificationLevel.MACHINE_CHECKED,tags=("FLT","Lean","formalization")),
 AIResearchArtifact("openai-navier-stokes-20260908","openai-math","Navier-Stokes existence and smoothness result","https://openai.com/index/navier-stokes-solution/","PDE","OpenAI internal model","published",VerificationLevel.MACHINE_CHECKED,tags=("Navier-Stokes","PDE","Lean")),
 AIResearchArtifact("openai-quasi-rh-20260930","openai-math","The quasi-Riemann hypothesis: zero-free half-plane Re(s)>7/8","https://github.com/openai/math","number_theory","OpenAI internal model","published",VerificationLevel.MACHINE_CHECKED,tags=("quasi-RH","zero-free region","Dirichlet L-functions")),
 AIResearchArtifact("openai-local-smoothing-20261026","openai-math","Local smoothing for the Euclidean wave equation","https://github.com/openai/math","harmonic_analysis","OpenAI internal model","published",VerificationLevel.MACHINE_CHECKED,tags=("local smoothing","Kakeya","Stein restriction","PDE")),
 AIResearchArtifact("openai-eth-20261026","openai-math","Exponential Time Hypothesis is false","https://github.com/openai/math","theoretical_computer_science","OpenAI internal model","published",VerificationLevel.MACHINE_CHECKED,tags=("ETH","complexity")),
 AIResearchArtifact("openai-vp-vnp-20261123","openai-math","VP and VNP are different","https://github.com/openai/math","theoretical_computer_science","OpenAI internal model","published",VerificationLevel.MACHINE_CHECKED,tags=("VP","VNP","complexity")),
)
