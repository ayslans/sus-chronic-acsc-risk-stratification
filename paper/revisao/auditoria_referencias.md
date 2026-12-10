# Auditoria de referências: janela 2021 a 2026 pela árvore de citações

**Método.** Para cada referência anterior a 2021, busquei no OpenAlex os artigos de periódico (tipos *article* e *review*, excluindo preprints) publicados a partir de 2021 que a citam diretamente (*forward citation tracking*), ordenados por relevância ao trecho em que a referência é usada. Os metadados (autores, volume, páginas) e a situação de retratação foram conferidos no Crossref e no OpenAlex. Antes de citar cada artigo novo, li o resumo dele, e o texto afirma apenas o que está no resumo. Scripts e saídas: `src/analysis/citetree.py`, `src/analysis/newrefs.py`, `~/paper_work/citetree.json`, `~/paper_work/newrefs.json` (WSL).

**Quartil JCR.** Não tenho acesso ao Journal Citation Reports da Clarivate. Por isso, **todas** as referências novas levam a marcação `[VERIFICAR QUARTIL JCR]`. Não assumi nenhum quartil. Dois periódicos SciELO (Ciência & Saúde Coletiva e Revista de Saúde Pública) podem não estar no Q1; se não estiverem, devem ser lidos como `[FALLBACK: Q2/CONFERÊNCIA]`.

**Desvio das regras.** Sete estudos empíricos brasileiros (Macinko 2010, Dourado 2011, Mendonça 2012, Rasella 2014, da Silva 2017, Pinto 2018, Gonçalves 2016) **não foram substituídos**, embora sejam anteriores a 2021. O manuscrito descreve o achado específico de cada um, inclusive na Tabela 15. Trocar a referência atribuiria esses achados a outros autores, o que fere a regra 4 (fidelidade semântica). Por isso, foram mantidos e **pareados** com estudos recentes da própria árvore de citações.

## Parte 1: matriz de auditoria e atualização

| Ref. original | Ação | Nova referência | Periódico e quartil JCR | DOI | Relação na árvore de citações e justificativa |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Paim et al. (2011) | Substituir | Padilha et al. (2025) | Lancet Reg. Health Am. `[VERIFICAR QUARTIL JCR]` | `10.1016/j.lana.2025.101295` | Cita Paim 2011. Atualiza o panorama do SUS: direito constitucional desde 1988, escala continental, desigualdades |
| Schmidt et al. (2011) | Substituir (frase reescrita) | Gaspar et al. (2021); Shi et al. (2021) | Lancet Reg. Health Am.; JMIR Public Health Surveill. `[VERIFICAR QUARTIL JCR]` | `10.1016/j.lana.2021.100042`; `10.2196/29693` | Ambos citam Schmidt 2011. A frase passou a afirmar o que eles sustentam: desigualdade de renda associada à morbidade por diabetes; multimorbidade dobra a chance de internação em idosos |
| Billings et al. (1993) | Manter seminal + parear | Duminy et al. (2022) | Health Policy `[VERIFICAR QUARTIL JCR]` | `10.1016/j.healthpol.2022.10.003` | Cita Billings 1993. Revisão sistemática de intervenções que reduzem internações sensíveis (médico de atenção primária, gestão do cuidado, coordenação) |
| Alfradique et al. (2009) | Manter seminal + parear | Oliveira et al. (2026) | Ciênc. Saúde Colet. `[VERIFICAR QUARTIL JCR]` | `10.1590/1413-8123202631.14422024` | Cita Alfradique e Pinto. Série nacional 2000–2022: 56,3 milhões de internações sensíveis (20,8%), estagnação em 2015–2019, queda em 2020–2021 e alta em 2022 |
| Rosano et al. (2013) | Manter | — | — | — | Cita-se o achado específico da revisão (51 estudos). Na árvore de citações não encontrei revisão sistemática de 2021 a 2026 equivalente |
| Macinko et al. (2010) | Manter + parear | Ferreira-Batista et al. (2023) | Health Econ. `[VERIFICAR QUARTIL JCR]` | `10.1002/hec.4676` | Cita Macinko 2010. Custo-benefício positivo da ESF, heterogêneo pela intensidade da cobertura |
| Dourado et al. (2011) | Manter + parear | Oliveira et al. (2026) | ver acima | ver acima | Cita Dourado 2011. Atualiza a tendência nacional até 2022 |
| Mendonça et al. (2012) | Manter | — | — | — | Achado local específico (Belo Horizonte); sem par 2021+ relevante no topo da árvore |
| Rasella et al. (2014) | Manter + parear | Mrejen et al. (2021) | Lancet Reg. Health Am. `[VERIFICAR QUARTIL JCR]` | `10.1016/j.lana.2021.100034` | Cita Rasella 2014. 5.411 municípios: qualidade da APS associada a só 4 de 24 desfechos |
| da Silva e Powell-Jackson (2017) | Manter + parear | Carneiro et al. (2021); Hone et al. (2022) | PLOS ONE; Lancet Reg. Health Am. `[VERIFICAR QUARTIL JCR]` | `10.1371/journal.pone.0248823`; `10.1016/j.lana.2022.100363` | Ambos citam da Silva 2017. Pará: −22% com +40% de cobertura; coorte do Rio: −3% por consulta da ESF |
| Pinto e Giovanella (2018) | Manter + parear | Oliveira et al. (2026) | ver acima | ver acima | Cita Pinto 2018; estende a série até 2022 |
| Gonçalves et al. (2016) | Manter + parear | Santos et al. (2023); Bonfim et al. (2024) | Rev. Saúde Pública; Ann. Fam. Med. `[VERIFICAR QUARTIL JCR]` | `10.11606/s1518-8787.2023057004879`; `10.1370/afm.3083` | Ambos citam Gonçalves 2016. Qualidade da APS (PMAQ): −2%/ano por 10 pontos; leitos: +6,4%. Modelo bayesiano espaço-temporal no Paraná |
| Inglis et al. (2015) | Substituir | Scholte et al. (2023) | Eur. Heart J. `[VERIFICAR QUARTIL JCR]` | `10.1093/eurheartj/ehad280` | Cita Inglis 2015. Metanálise de 92 estudos (36.549 pacientes): OR 0,81 na 1ª internação por IC; IRR 0,85. **A justificativa do RR do cenário foi reescrita com base nela** |
| Koehler et al. (2018) | Manter (ensaio) + parear | Kerwagen et al. (2023) | Eur. J. Heart Fail. `[VERIFICAR QUARTIL JCR]` | `10.1002/ejhf.2948` | Continuidade de autoria (grupo TIM-HF2). Efeito em todo o espectro de fração de ejeção (IRR 0,72 a 0,93) |
| Moran (1950) | Manter seminal + parear | Westerholt (2023) | Geogr. Anal. `[VERIFICAR QUARTIL JCR]` | `10.1111/gean.12349` | Na árvore de Assunção e Reis; inferência sobre o I de Moran |
| Assunção e Reis (1999) | Manter seminal + parear | Westerholt (2023) | ver acima | ver acima | Cita Assunção e Reis 1999 |
| Anselin (1995) | Manter seminal | — | — | — | Candidatos 2021+ sem resumo disponível para confirmar o uso de LISA; nenhum par citado sem verificação |
| Benjamini e Hochberg (1995) | Manter seminal | — | — | — | Candidatos 2021+ fora do domínio de saúde |
| Caldas de Castro e Singer (2006) | Manter seminal | — | — | — | Idem |
| Marshall (1991) | Manter seminal + parear | Hsu et al. (2023) | J. Epidemiol. `[VERIFICAR QUARTIL JCR]` | `10.2188/jea.JE20210276` | Cita Marshall 1991. Bayes empírico estabiliza taxas; krigagem estabilizada |
| Besag et al. (1991) | Manter seminal + parear | MacNab (2022) | Spat. Stat. `[VERIFICAR QUARTIL JCR]` | `10.1016/j.spasta.2022.100593` | Cita Besag 1991. Revisão de mapeamento bayesiano de doenças (resumo indisponível; citado só como revisão, pelo título) |
| Riebler et al. (2016) | Manter seminal + parear | MacNab (2022) | ver acima | ver acima | Idem |
| Shuman et al. (2013); Ortega et al. (2018) | Manter seminal + parear | Leus et al. (2023) | IEEE Signal Process. Mag. `[VERIFICAR QUARTIL JCR]` | `10.1109/MSP.2023.3262906` | Cita Ortega 2018; continuidade de autoria (Shuman e Ortega coautores) |
| Rey e Anselin (2007) | Substituir | Rey et al. (2022) | Geogr. Anal. `[VERIFICAR QUARTIL JCR]` | `10.1111/gean.12276` | Cita Rey 2007; mesmos autores. Descrição atual do ecossistema PySAL |
| Roberts et al. (2017) | Manter seminal + parear | Linnenbrink et al. (2026) | Ecography `[VERIFICAR QUARTIL JCR]` | `10.1002/ecog.08938` | Cita Roberts 2017. Desenho de validação conforme a distribuição dos dados de treino |
| Collins et al. (2015) TRIPOD | Substituir | Collins et al. (2024) TRIPOD+AI | BMJ `[VERIFICAR QUARTIL JCR]` | `10.1136/bmj-2023-078378` | Mesmos autores; o TRIPOD+AI substitui o checklist de 2015, que "should no longer be used". Tabela 4 renomeada |
| Hanley e McNeil (1982) | Manter seminal + parear | Kohn e Newman (2023) | J. Clin. Epidemiol. `[VERIFICAR QUARTIL JCR]` | `10.1016/j.jclinepi.2023.07.020` | Cita Hanley 1982; interpretação da AUC (citado pelo título; resumo indisponível) |
| Obermeyer et al. (2019) | Manter seminal + parear | Chin et al. (2023) | JAMA Netw. Open `[VERIFICAR QUARTIL JCR]` | `10.1001/jamanetworkopen.2023.45050` | Cita Obermeyer 2019. Princípios para mitigar viés ao longo do ciclo de vida do algoritmo |
| Efron e Tibshirani (1993); He et al. (2015); Glorot e Bengio (2010); Clevert et al. (2016); Lakshminarayanan et al. (2017) | Manter seminal | — | — | — | Origem do método usado (bootstrap, inicialização, ELU, ensemble). Um par recente não sustentaria nenhuma frase do texto |
| Raasveldt e Mühleisen (2019); Nedel (2019); PySUS; DATASUS; TabNet; IBGE; ANS | Manter | — | — | — | Software e fontes oficiais de dados |
| Grinsztajn et al. (2022); Kadra et al. (2021) | Manter | — | — | — | Já na janela 2021 a 2026 |

## Resultado

- **Substituídas (5):** Paim 2011, Schmidt 2011, Inglis 2015, Rey 2007, Collins 2015.
- **Referências novas (22), todas de 2021 a 2026, com DOI conferido e nenhuma retratada:** Padilha 2025, Gaspar 2021, Shi 2021, Oliveira 2026, Carneiro 2021, Hone 2022, Santos 2023, Ferreira-Batista 2023, Mrejen 2021, Duminy 2022, Bonfim 2024, Scholte 2023, Kerwagen 2023, Westerholt 2023, MacNab 2022, Hsu 2023, Rey 2022, Leus 2023, Linnenbrink 2026, Collins 2024, Chin 2023, Kohn 2023.
- **Tabela 15** ganhou 5 linhas (Mrejen, Hone, Santos, Bonfim, Oliveira).

## Pendências para você

- [ ] Confirmar o quartil JCR de cada periódico novo no Journal Citation Reports.
- [ ] Ler o texto completo de MacNab 2022 e Kohn e Newman 2023, citados só pelo título porque não havia resumo disponível.
- [ ] Decidir se mantém os 7 estudos brasileiros anteriores a 2021 (recomendação: manter, pela fidelidade semântica) ou se prefere reescrever a revisão em torno da evidência recente.
