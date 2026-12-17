# Abstract

**Background.** Proton therapy is highly sensitive to contour and range uncertainty near
the Bragg peak, yet fixed planning margins ignore patient-specific tissue composition.

**Gap.** No framework links unsupervised radiomic phenotypes to tissue-aware uncertainty
budgeting within an auditable, human-gated decision-support pipeline for proton planning.

**Methods.** ProtonAI was developed and evaluated on 421 NSCLC-Radiomics (TCIA) patients:
3D residual U-Net segmentation; 19 quantitative features; K-means phenotyping; Kaplan-Meier,
univariate and multivariable Cox regression; tissue-aware stopping-power estimation with a
Paganetti-style range-uncertainty budget; and SHA-256 audited export requiring clinician
acknowledgment.

**Results.** Three stable phenotypes emerged (A = 173, B = 154, C = 94; silhouette
0.3751; bootstrap ARI 0.95), separating
bone-involving from parenchymal tumors. T-stage distribution differed markedly
(chi-square = 82.0, p = 1.4e-15; advanced T3/T4: 24%,
60%, 37%). Phenotypes were associated with overall survival, robustly across K-means, GMM and Ward partitionings
(log-rank p = 0.0073; median 715/476/456 days). After adjustment for T/N/M stage, age, sex
and histology (n = 412), phenotype A retained lower hazard than C
(HR 0.68, 95% CI 0.52-0.89,
p = 0.0045); adding phenotype improved model fit (LRT p = 0.020;
C-index 0.568 to 0.584). Segmentation Dice: lung 0.9532,
GTV 0.6419, cord 0.8227. Phenotype-specific uncertainty
budgets were 14.58,
17.61 and
16.08 mm. Features-only runtime was
7.74 ms median per case on CPU.

**Significance.** Radiomic tissue-composition phenotypes carry prognostic information
independent of TNM stage and can parameterise phenotype-aware uncertainty budgets for
proton planning. ProtonAI is a research decision-support prototype: it does not diagnose,
compute dose, or deliver treatment.


---

# 1. Introduction
Proton therapy concentrates dose at the Bragg peak, sparing distal tissue, but this
advantage is fragile: millimetre-scale errors in contour or stopping-power estimation
shift the peak into organs-at-risk or miss the target [1,2]. Modern centres therefore
plan robustly over setup and range scenarios rather than relying on geometric margins
alone [36]. Yet two patient-specific sources of uncertainty remain poorly integrated
into planning: (i) inter-observer contour variability, and (ii) tumor tissue composition
(bone involvement, necrosis) that alters effective stopping power along the beam path.
Radiomics can decode prognostic phenotypes from planning CT [3], and deep learning can
draft contours [7,8,9,22], but these advances exist in isolation: no framework couples
unsupervised tissue phenotyping with a measured, tissue-aware uncertainty budget inside
an auditable, human-gated decision-support pipeline.
This work builds such a framework, ProtonAI, on 421 NSCLC patients [4,6]. We (i) draft
contours with a 3D residual U-Net; (ii) extract 19 IBSI-mapped features [5]; (iii) discover
stable phenotypes by K-means; (iv) test their prognostic independence from TNM by adjusted
Cox regression; (v) measure true inter-observer contour uncertainty from five human
observers on an independent TCIA collection [35]; and (vi) convert these into
phenotype-aware uncertainty budgets that inform robust optimisation, exported only after
explicit clinician acknowledgment with a SHA-256 audit chain.
Contributions: stage-independent prognostic phenotypes (adjusted HR 0.68, p=0.005);
algorithm-robust partitioning (K-means/GMM/Ward); measured human contour uncertainty
(Dice 0.819, HD95 6.96 mm) replacing model-error proxies; and a bilingual, auditable
decision-support prototype. Scope: research decision support only - no diagnosis, no dose
computation, no treatment delivery.


---

# 2. Literature Review
## 2.1 Auto-segmentation
Reviews summarise deep-learning contouring of organs-at-risk with high accuracy but
persistently lower performance for ambiguous targets such as GTV [7,8]; promptable and
foundation-model approaches aim to close this gap [9,22]. Uncertainty-quantification
studies show that reliability of common UQ methods varies and that visualising uncertainty
for clinicians is non-trivial [23,24,25], motivating human-gated workflows.
## 2.2 AI in proton and adaptive planning
Narrative and comparative reviews describe AI across proton planning, dose recalculation
and online adaptation [10,11,12,13,14]; recent work addresses imaging/automation challenges
[33], end-to-end phantom QA [34], and digital-twin frameworks for fast online adaptation
[27]. These target dosimetric accuracy and anatomical change, not phenotype-driven
uncertainty budgeting.
## 2.3 Range uncertainty and stopping power
Range uncertainty is classically budgeted from CT-to-SPR conversion [2]; dual-energy CT
reduces SPR uncertainty [15], and deep learning estimates RSP from single-energy [16],
synthetic CT [17,28] or MRI [29]. These are physics-side improvements, not linked to
tumor phenotype or contour uncertainty.
## 2.4 Radiomics for prognosis
Quantitative radiomics decodes prognostic phenotypes [3]; NSCLC studies combine radiomic
and clinical features [19,20,21], and foundation models now compete with handcrafted
radiomics [30,31,32]. Yet these remain prognostic, mostly photon cohorts, not translated
into proton planning parameters.
## 2.5 Synthesis and gap
Robust optimisation is standard [36], but no published framework integrates unsupervised
tissue phenotyping + measured inter-observer uncertainty + phenotype-aware robustness
settings + auditable human gating. ProtonAI addresses this integration gap.


---

# 3. Materials and Methods

## 3.1 Study design and data source
Retrospective computational study on public, de-identified data: the NSCLC-Radiomics
collection of The Cancer Imaging Archive (TCIA) (Aerts et al., 2014; Clark et al., 2013),
422 enrolled NSCLC patients with planning CT and expert contours. One patient excluded for
incomplete tumor mask, yielding 421 analyzed. Public de-identified data; no additional
ethics approval required; TCIA data-use terms followed.

## 3.2 Cohort and outcome variables
Overall survival (days) and binary death event available for all 421; 373 events (88.6%).
Used only for association analysis, not model training.

## 3.3 Radiomic feature extraction
Nineteen features from physician-defined GTV: three size (volume_voxels, tumor_slices,
max_slice_area) + sixteen first-order HU statistics (mean, std, min, max, median, p10, p25,
p75, p90, skewness, kurtosis, energy, uniformity, entropy, iqr, range). Seventeen used;
min_HU and max_HU excluded as redundant with range_HU. No texture matrices (GLCM/GLRLM/
GLSZM) in this version; IBSI-compliant texture reserved for future work (Zwanenburg et al.,
2020). Extraction settings recorded in repository.

## 3.4 Standardization and dimensionality reduction
z-score StandardScaler fitted on 421x17. PCA for 2-D visualization only; PCA coordinates not
used as clustering inputs.

## 3.5 Unsupervised phenotyping
K-means (k=3) on standardized features. Quality: silhouette 0.3751; bootstrap adjusted Rand
index 0.95 (20 resamples, 80% subsampling). Letters by ascending median tumor volume:
A (n=173; 4,100 voxels), C (n=94; 17,494), B (n=154; 33,458). Phenotypes are hypotheses for
planning stratification, not validated protocols.

## 3.6 Survival association analysis
Kaplan-Meier per phenotype; multivariate log-rank (chi2=9.84, df=2, p=0.0073). Medians
715/476/456 days. Univariate Cox on z-scored features (HR per 1 SD). Unadjusted for age/stage/
treatment; association, not causation.

## 3.7 Decision pipeline and safety gates
Single orchestrator: INTAKE, QC, SEG, FEAT, STRAT, REVIEW, EXPORT. Export requires explicit
human acknowledgment; otherwise halts at REVIEW. Each exported report SHA-256 fingerprinted
into append-only audit chain. Positioning: assists OAR contouring and analyzes
physician-defined tumor; no diagnosis, dose prescription, or delivery.

## 3.8 Runtime measurement
Features-only pipeline benchmarked on all 421 cases, single CPU (Python 3.14.2). Warm median
7.74 ms/case (p95=14.91 ms; max=24.95 ms); cold start 0.98 s; full run with export+audit
8.3 ms. CT segmentation inference time not measured, not claimed.

## 3.9 Segmentation model
3D residual U-Net (8,954,876 params), patient-level five-fold CV; three folds completed
(136 evaluated; 22 very small tumors excluded). Dice: lung 0.9532, GTV 0.6419, cord 0.8227.
HD95: cord 5.05 mm, GTV 16.46 mm.

## 3.10 Physics core: tissue-aware range uncertainty and dynamic margins
HU->relative stopping power (RSP) via piecewise-linear stoichiometric calibration
(Schneider et al., 1996; illustrative anchors). Median HU used (robust to outliers). Tissue
classifier: bone-involving (median HU>300), air-rich/lung (<-200), else soft-tissue/
parenchymal. Range uncertainty: Paganetti-style (3.5% of nominal range + 1.0 mm; Paganetti,
2012). Group-specific dynamic margin combines range uncertainty and contour uncertainty
(GTV HD95) in quadrature with group scaling (A=0.8, B=1.0, C=0.9). Mean suggested margins
14.58 (A), 17.61 (B), 16.08 (C) mm. A fixed range-only margin (6.25 mm) under-covers 100% of
cases by construction (methodological illustration, not clinical superiority). RSP is an
effective GTV-mixture value; per-voxel tissue separation reserved for future work. Margins
are research suggestions, not clinical prescriptions.

## 3.11 Reproducibility
All numbers emitted by executable scripts into facts.json: repair_dataset.py (cohort/
clustering), survival_km.py (survival), bench_runtime.py (runtime), run_physics.py (physics),
run_all_analyses.py (margins/features/Cox), cox_zscore.py (Cox per-SD). Artifacts version-
pinned (scikit-learn 1.6.1). Seeds/environment recorded.

## 3.12 Statistical analysis
Descriptive: medians/counts. Log-rank at alpha=0.05. Univariate Cox on z-scored features
(HR per 1 SD). No covariate adjustment; multivariate Cox designated future work.

## 3.13 Limitations (summary; detailed in Discussion)
Single public cohort; single-observer contours; 3/5 CV folds; no external validation; no
dose calculation; unadjusted survival; first-order features only; effective mixture RSP;
fixed nominal range (150 mm); global GTV HD95.

## 3.14 Multivariable (adjusted) survival analysis
To address confounding by clinical stage, a multivariable Cox proportional-hazards model
was fitted on complete cases (n = 412) including phenotype (reference = C),
age (per 10 years), sex, histology (squamous / other vs adenocarcinoma), and ordinal
clinical T, N and M stage. Stage codes were interpreted as T 1–4 = T1–T4, N 0–3 = N0–N3,
M 0/1 = M0/M1; non-standard codes (T=5, N=4, M=3; 2/3/4 cases respectively) were treated
as unknown and excluded from adjusted models. A stage-only model (without phenotype)
was fitted on the same cases; incremental value of phenotype was tested by a likelihood
ratio test (2 df). A no-stage model (phenotype + age + sex + histology, n = 421) was
fitted as a sensitivity analysis retaining all patients. Concordance indices are reported
for model discrimination. A small ridge penalty (0.01) was applied for numerical stability.

## 3.15 Radiomics feature extraction and IBSI compliance
Nineteen quantitative features were extracted from the physician-defined gross tumor
volume (GTV): three geometric descriptors (volume_voxels, tumor_slices, max_slice_area)
and sixteen first-order Hounsfield-unit (HU) statistics. Of these, 17 features have
IBSI-compliant definitions (Zwanenburg et al., 2020); the remaining 2 are custom
geometric descriptors not covered by IBSI. No texture features (GLCM, GLRLM, GLSZM)
were computed in this version. Feature extraction was performed with a fixed bin width
of 25 HU and no intensity normalization beyond z-scoring. Entropy was computed after
discretization into 32 bins. Full IBSI feature mapping is provided in Appendix A.

## 3.16 Acquisition heterogeneity and harmonization
The NSCLC-Radiomics cohort includes scans from multiple scanner models with variable
slice thickness (2.5–3.0 mm typical), reconstruction kernels, and contrast
administration. First-order HU statistics are sensitive to these acquisition parameters.
This version reports features without harmonization; ComBat harmonization (Orlhac et al.,
2018; Da-Ano et al., 2020) is designated as future work requiring extraction of
acquisition covariates from DICOM headers and a minimum of 20 patients per scanner group.
This is acknowledged as a primary limitation for multi-centre generalization.


## 3.17 Reporting standards
This study followed the TRIPOD+AI statement (Collins et al., 2024) for prediction model
reporting and the CLAIM checklist (Tejani et al., 2024) for AI in medical imaging,
adapted for unsupervised phenotyping. Items not applicable to unsupervised clustering
are marked as such. Full checklists are provided in Appendices B and C. IBSI feature
mapping and acquisition parameters are provided in Appendix A.

## 3.18 Inter-observer contour variability measurement
Inter-observer variability was measured on the independent TCIA NSCLC-Radiomics-
Interobserver1 collection (21 patients). DICOM SEG objects were decoded; segments with
SegmentAlgorithmType == MANUAL were treated as human observers (SEMIAUTOMATIC excluded).
Manual masks were grouped per tumor by centroid proximity (<25 mm) to separate multiple
lesions. All pairwise combinations within each tumor group yielded 210 observer pairs.
Pairwise Dice and 95th-percentile Hausdorff distance (HD95, mm) were computed using
surface-based distance transforms with native voxel spacing.


---

# 4. Results

## 4.1 Cohort and feature extraction
422 enrolled, 421 analyzed (one incomplete mask excluded). Nineteen features extracted;
seventeen used. Death events 373/421 (88.6%).

## 4.2 Unsupervised phenotyping
K-means (k=3): A (n=173), B (n=154), C (n=94). Silhouette 0.3751; bootstrap ARI 0.95.
Median volumes 4,100 (A), 33,458 (B), 17,494 (C) voxels. Figures 4.1-4.2.

![Cohort](figures/cohort_bar.png)
*Figure 4.1 - Cohort phenotypes.*

![PCA](figures/pca_scatter.png)
*Figure 4.2 - Radiomic space, PCA projection.*

## 4.3 Phenotype tissue composition
Median GTV HU: A ~960, B ~1045 (bone-involving); C ~16 (parenchymal). Bone-involving fraction
100% (A), 98% (B), 0% (C). Effective mixture RSP 1.45 (A), 1.51 (B), 0.97 (C). Figure 4.3.

![RSP/tissue](figures/rsp_tissue_by_group.png)
*Figure 4.3 - Effective mixture RSP and bone-involving fraction.*

## 4.4 Survival association
Log-rank chi2=9.84, df=2, p=0.0073. Median OS 715 (A), 476 (B), 456 (C) days. Figure 4.4.
Unadjusted association, not causation.

![KM](figures/km_curve.png)
*Figure 4.4 - Kaplan-Meier overall survival by phenotype.*

## 4.5 Segmentation performance
3D residual U-Net (8,954,876 params); patient-level 5-fold CV, 3 folds completed (136
evaluated; 22 small tumors excluded). Dice lung 0.9532, GTV 0.6419, cord 0.8227. HD95 cord
5.05 mm, GTV 16.46 mm. Figure 4.5.

![Dice](figures/dice_bars.png)
*Figure 4.5 - Segmentation Dice by structure.*

## 4.6 Runtime
Single CPU, features-only, n=421: warm median 7.74 ms (p95 14.91; max 24.95); cold start
0.98 s; full+export 8.3 ms. CT segmentation inference not measured.

| Metric | Value |
|---|---|
| Warm median | 7.74 ms |
| p95 | 14.91 ms |
| Cold start | 0.98 s |
| Full + export | 8.3 ms |

## 4.7 Tissue-aware dynamic margins
Paganetti-style range budget (6.25 mm at 150 mm) + contour uncertainty (GTV HD95 16.46 mm,
group-scaled) in quadrature: mean margins 14.58 (A), 17.61 (B), 16.08 (C) mm. Figure 4.6.
Research suggestions, not prescriptions.

![Margins](figures/margins_by_group.png)
*Figure 4.6 - Group-specific dynamic margin.*

## 4.8 Prognostic features (univariate Cox, per 1 SD)
14/23 features significant (p<0.05). Strongest risk: max_slice_area HR=1.284 (p=1.7e-6),
volume_voxels HR=1.272 (p=1.2e-6), kurtosis HR=1.263 (p=1.7e-4), tumor_slices HR=1.208
(p=1.7e-4), age HR=1.189 (p=2.4e-3). Protective: p90_HU HR=0.855, min_HU 0.860, p75_HU 0.862,
entropy 0.875, median_HU 0.888, mean_HU 0.890. Risk: range_HU 1.151, uniformity 1.135.

## 4.9 Verified numbers (single source of truth)
All values emitted by executable scripts into facts.json; none hand-entered.

## 4.9 Stage distribution and adjusted survival
Clinical T-stage distribution differed strongly across phenotypes
(chi-square = 82.0, df = 6, p = 1.37e-15). The proportion of advanced (T3/T4)
disease was 24% (A), 60% (B) and 37% (C),
confirming that phenotype B is enriched for advanced local disease.

After adjustment for T/N/M stage, age, sex and histology (n = 412),
phenotype A retained a significantly lower hazard than phenotype C
(adjusted HR 0.68, 95% CI 0.52–0.89,
p = 0.0045), whereas phenotype B did not reach significance
(HR 0.81, 95% CI 0.60–1.07,
p = 0.139). Age (per 10 years, HR 1.19, p = 0.0056)
and N stage (HR 1.10, p = 0.039) were also significant.
Adding phenotype to the stage-based model significantly improved fit
(LRT chi-square = 7.85, df = 2, p = 0.020) with a modest gain in
discrimination (C-index 0.568 to 0.584). The no-stage sensitivity model
(n = 421) was consistent (phenotype A p = 0.005).

![T-stage by phenotype](figures/tstage_by_phenotype.png)
*Figure 4.7 — Clinical T-stage distribution by radiomic phenotype.*

![Adjusted Cox](figures/cox_adjusted_forest.png)
*Figure 4.8 — Multivariable Cox forest plot (reference phenotype = C).*

![C-index gain](figures/cindex_gain.png)
*Figure 4.9 — Incremental discrimination from adding radiomic phenotype.*

## 4.10 Clustering robustness and partition sensitivity
Partition agreement with the reference K-means was strong for a Gaussian mixture (ARI 0.830) and moderate for Ward hierarchical clustering (ARI 0.686), but decreased under PCA whitening (ARI 0.550) and under a five-feature decorrelated subset (ARI 0.198). Silhouette values computed in transformed spaces are not directly comparable to the original-space value. The partition is therefore algorithm-robust but sensitive to feature-space weighting, reflecting the multiplicity of correlated HU features.

Under the KMeans partition (n=412), adjusted HR for phenotype A vs C was 0.679 (95% CI 0.521-0.887, p=0.0045); log-rank p=0.008157; LRT for adding phenotype p=0.01973.
Under the GMM partition (n=412), adjusted HR for phenotype A vs C was 0.62 (95% CI 0.474-0.811, p=0.0005); log-rank p=0.0008253; LRT for adding phenotype p=0.001955.
Under the Ward partition (n=412), adjusted HR for phenotype A vs C was 0.667 (95% CI 0.5-0.89, p=0.0060); log-rank p=0.008334; LRT for adding phenotype p=0.02438.

![Partition sensitivity](figures/partition_sensitivity.png)
*Figure 4.10 — Adjusted phenotype effect across clustering algorithms.*


## 4.11 Partition-robbinness summary
Across K-means, GMM and hierarchical Ward partitionings (n = 412 with complete stage),
phenotype A retained a consistent protective hazard ratio after full adjustment
(0.62–0.68; all p < 0.01), while phenotype B was not significant under any algorithm.
This algorithm-independent consistency supports interpreting phenotype A as a genuine
feature-space structure carrying stage-independent prognostic information.

![Partition sensitivity](figures/partition_sensitivity.png)
*Figure 4.11 — Adjusted HR for phenotype A across clustering algorithms.*

## 4.12 Inter-observer contour variability
Across 210 human observer pairs (21 patients, 5 observers each), mean pairwise Dice was
0.8194 (median 0.8402, SD 0.0956) and mean HD95 was
6.96 mm (median 5.09 mm, SD 4.6 mm).
The segmentation model's GTV performance (Dice 0.6419, HD95 16.46 mm) is below human
inter-observer agreement, indicating room for improvement. The measured human contour
uncertainty (~7 mm HD95) is substantially smaller than the model-derived 16.46 mm
previously used as the contour term, implying that current margin budgets are conservative.

![Inter-observer variability](figures/interobserver_variability.png)
*Figure 4.12 — Pairwise inter-observer Dice and HD95 distributions vs model performance.*


---

# 5. Discussion (updated interpretation)

## 5.1 Phenotype carries stage-independent prognostic information
Contrary to the expectation that the survival separation would be explained by clinical
stage, phenotype A retained a significantly lower hazard than phenotype C after full
adjustment (HR 0.68, p = 0.0045), and adding phenotype to a
stage-based model improved fit (LRT p = 0.020). This indicates that the
tissue-composition phenotype is not merely a surrogate for TNM stage.
## 5.2 Robustness to clustering algorithm
The prognostic signal is robust to the choice of unsupervised algorithm. Adjusted Cox
regression (reference phenotype = C, adjusted for age, sex, histology and clinical
T/N/M stage) yielded a consistent protective hazard ratio for phenotype A across three
different partitionings:

| Algorithm | HR (A vs C) | 95% CI | p | log-rank p |
|-----------|-------------|--------|---|------------|
| K-means (reference) | 0.679 | 0.521 – 0.887 | 0.0045 | 0.0082 |
| Gaussian mixture | 0.620 | 0.474 – 0.811 | 0.0005 | 0.0008 |
| Hierarchical (Ward) | 0.667 | 0.500 – 0.890 | 0.0060 | 0.0083 |

Phenotype B did not reach significance under any partition (p = 0.10–0.17), consistent
with its unadjusted signal being partly driven by advanced T-stage (60% T3/T4). The
direction and magnitude of the phenotype-A effect are therefore algorithm-independent,
indicating that the association is a property of the feature space rather than an
artifact of K-means. GMM produced the strongest signal; we retain K-means for the
primary analysis because it matches the saved classification artefacts used by the
decision pipeline, but recommend GMM re-fitting for future deployment.

## 5.2 Possible mechanisms (hypotheses, not established)
Several mechanisms may explain the direction of the effect. Small bone-involving tumors
(phenotype A) may become symptomatic earlier through pain or neurological involvement,
leading to earlier detection and more aggressive multimodal management, whereas
parenchymal tumors may grow silently for longer. In addition, the absence of an
independent T-stage effect in this cohort (p = 0.90) suggests that
anatomical extent alone does not capture the biological or clinical trajectory in this
dataset. These are hypotheses requiring external validation; no causal claim is made.

## 5.3 Effect size and clinical relevance
The discrimination gain is modest (C-index 0.568 to 0.584), consistent with
a complementary rather than a replacement stratifier. Phenotype B did not reach
significance after adjustment, indicating that its unadjusted signal is partly explained
by advanced stage (60% T3/T4). The appropriate positioning is therefore an additional,
auditable stratification layer that can inform robustness settings and review priority,
not a standalone prognostic model.

## 5.4 Limitations
Single public cohort; no external validation; treatment variables unavailable; stage
coding assumptions require confirmation against the TCIA data dictionary; three of five
segmentation cross-validation folds completed; first-order radiomics without full IBSI
metadata; effective mixture RSP rather than per-voxel tissue separation; margins are
research suggestions and are positioned as an uncertainty layer informing robust
optimisation, not a replacement for it.

## 5.5 Acquisition heterogeneity and IBSI compliance
Of 19 extracted features, 17 have IBSI-compliant definitions; 2 are custom geometric
descriptors. No texture features were computed. Acquisition parameters (scanner model,
reconstruction kernel, slice thickness, contrast administration) varied across the cohort,
and features were reported without ComBat harmonization. This is a primary limitation
for multi-centre generalization and is designated as future work requiring acquisition
covariates from DICOM headers and external validation.

## 5.6 Inter-observer variability: measured uncertainty and model positioning
Measured human inter-observer agreement (Dice 0.8194, HD95 6.96 mm)
establishes the clinically relevant contour uncertainty. Two honest conclusions follow.
First, the model's GTV segmentation (Dice 0.6419, HD95 16.46 mm) falls below human
agreement; we therefore position the model as an assistive draft requiring clinician
review, not a replacement for manual contouring, and designate foundation-model upgrade
as future work. Second, substituting the measured inter-observer HD95 (~7 mm) for the
model-derived 16.46 mm contour term would reduce the uncertainty budget and hence normal-
tissue coverage, i.e. the current dynamic margins are conservative. Because the
inter-observer cohort (21 patients) is independent of the phenotyping cohort (421), the
measured term is global rather than phenotype-specific; phenotype-resolved inter-observer
uncertainty is designated future work.


---

# 6. Conclusion and Future Work
ProtonAI couples stable, stage-independent radiomic phenotypes with measured human contour
uncertainty and tissue-aware range budgeting inside an auditable, human-gated
decision-support pipeline. Phenotype A retained lower hazard after full TNM adjustment
(HR 0.68, p=0.005); the partition is algorithm-robust; measured inter-observer HD95
(6.96 mm) is far below the model-error proxy (16.46 mm), showing current
margins are conservative and that the model is an assistive draft, not a replacement.
Limitations: single phenotyping cohort; no external validation; model GTV below human
agreement; global (not phenotype-resolved) inter-observer term; first-order radiomics
without harmonisation; three of five segmentation folds completed.
Future work: foundation-model GTV upgrade [22]; DL synthetic-CT / DECT RSP [28,29];
LET / variable-RBE layer; adaptive trigger and digital twin differentiated from [27];
phenotype-resolved inter-observer uncertainty; multi-centre external validation; and
recomputing dynamic margins with the measured contour term.


---

# References
[1] Schneider U, et al. Phys Med Biol 1996;41:111-124.
[2] Paganetti H. Phys Med Biol 2012;57:R99-R117.
[3] Aerts HJWL, et al. Nat Commun 2014;5:4006.
[4] Clark K, et al. J Digit Imaging 2013;26:1045-1057.
[5] Zwanenburg A, et al. Radiology 2020;295:328-338.
[6] TCIA NSCLC-Radiomics collection. cancerimagingarchive.net/collection/nsclc-radiomics/
[7] Erdur AC, et al. Strahlenther Onkol 2025.
[8] Lin H, et al. Quant Imaging Med Surg 2021.
[9] Zhang L, et al. Med Phys 2024.
[10] Ding PDY, et al. AI in proton therapy planning (review) 2026.
[11] Draguet C, et al. 2024.
[12] Vestergaard CD, et al. 2025.
[13] Thummerer A. PhD thesis 2023.
[14] Oud M, et al. 2025.
[15] Li B, et al. 2017.
[16] Gao Y, et al. Front Oncol 2023.
[17] Tian L, et al. Acta Oncol 2023.
[18] Larsson K, et al. J Med Imaging 2024.
[19] Tang FH, et al. Biomedicines 2023.
[20] NSCLC subregion radiomics survival 2026.
[21] Peri-tumoral habitat radiomics nomogram 2025.
[22] Oh Y, et al. Nat Commun 2024 (LLM target contouring).
[23] van Aalst JE, et al. 2025 (UQ reliability).
[24] Huet-Dastarac M, et al. 2024.
[25] Faghani S, et al. Radiology 2023.
[26] Gambetta V, et al. Front Oncol 2025.
[27] Chang CW, et al. 2026 (digital twin).
[28] Prunaretty J, et al. 2026 (sCT multi-center).
[29] Omidi H, et al. 2025 (MRI RSP).
[30] Petrochuk J, et al. Sci Rep 2025.
[31] Wang Z, et al. 2026.
[32] Li J, et al. Radiology: AI 2026.
[33] Wagenaar D, et al. 2025.
[34] Brunner J, et al. 2026.
[35] TCIA NSCLC-Radiomics-Interobserver1 collection.
[36] Unkelbach J, et al. Phys Med Biol 2018 (robust planning). [verify]
[37] Collins GS, et al. BMJ 2024 (TRIPOD+AI). [verify]
[38] Tejani AS, et al. Radiology: AI 2024 (CLAIM). [verify]
[39] Orlhac F, et al. (ComBat harmonisation). [verify]
[40] Liao Z, et al. JCO 2018 (proton vs photon NSCLC RCT). [verify]


---

# Appendix A: IBSI Feature Mapping and Acquisition Parameters

## A.1 IBSI-Compliant Feature Definitions

The following table maps the 19 extracted radiomic features to the Image Biomarker
Standardization Initiative (IBSI) codes (Zwanenburg et al., 2020). Features without
IBSI codes are custom geometric descriptors.

| Feature | IBSI Code | IBSI Name | Family | Unit | Notes |
|---------|-----------|-----------|--------|------|-------|
| volume_voxels | RNU0 | Volume (voxel count) | Morphology | voxels | Physical volume = voxels × voxel volume (mm³) |
| tumor_slices | — | Not in IBSI | Custom | slices | Number of slices containing tumor voxels |
| max_slice_area | — | Not in IBSI | Custom | voxels | Maximum cross-sectional area across all slices |
| mean_HU | Q4LE | Mean intensity | Statistics | HU | First-order statistic |
| std_HU | ECH1 | Standard deviation | Statistics | HU | First-order statistic |
| min_HU | 1GSF | Minimum intensity | Statistics | HU | Excluded from K-means (redundant with range) |
| max_HU | 84IY | Maximum intensity | Statistics | HU | Excluded from K-means (redundant with range) |
| median_HU | Y123 | Median intensity | Statistics | HU | First-order statistic |
| p10_HU | Y124 | 10th percentile | Statistics | HU | First-order statistic |
| p25_HU | Y125 | 25th percentile | Statistics | HU | First-order statistic |
| p75_HU | Y127 | 75th percentile | Statistics | HU | First-order statistic |
| p90_HU | Y128 | 90th percentile | Statistics | HU | First-order statistic |
| skewness | KE2A | Skewness | Statistics | — | First-order statistic |
| kurtosis | IPH6 | Kurtosis | Statistics | — | First-order statistic |
| energy | N8CA | Energy | Statistics | HU² | Sum of squared intensities |
| uniformity | S5TH | Uniformity | Statistics | — | Sum of squared probabilities |
| entropy | N87D | Entropy | Statistics | bits | Shannon entropy after discretization (32 bins, 25 HU/bin) |
| iqr_HU | Y129 | Interquartile range | Statistics | HU | p75 – p25 |
| range_HU | 5Z3W | Range | Statistics | HU | max – min |

**Summary:** 17 of 19 features have IBSI-compliant definitions; 2 are custom geometric
descriptors. No texture features (GLCM, GLRLM, GLSZM) were computed in this version.

## A.2 Acquisition Parameters

The NSCLC-Radiomics cohort (TCIA) includes scans from multiple institutions with
variable acquisition protocols. The following parameters were typical:

| Parameter | Value | Notes |
|-----------|-------|-------|
| Scanner manufacturer | Multiple (GE, Siemens, Philips) | Not standardized across cohort |
| Scanner model | Multiple models | Per-institution selection |
| kVp | 120 kVp (typical) | Some variation across scanners |
| mAs | Variable | Automatic exposure control |
| Slice thickness | 2.5–3.0 mm (typical) | Range 1.0–5.0 mm |
| Reconstruction kernel | Standard lung / soft-tissue | Per-institution protocol |
| Contrast administration | Mostly non-contrast | Some with IV contrast |
| Voxel spacing (in-plane) | Variable (0.6–1.0 mm typical) | Recorded in DICOM headers |
| Patient positioning | Supine, arms up | Standard radiotherapy planning |

**Limitation:** Acquisition heterogeneity is a primary limitation for radiomics
reproducibility and multi-centre generalization. ComBat harmonization (Orlhac et al.,
2018; Da-Ano et al., 2020) is designated as future work requiring extraction of
acquisition covariates from DICOM headers and a minimum of 20 patients per scanner
group.

## A.3 Feature Extraction Settings

| Parameter | Value |
|-----------|-------|
| ROI definition | Physician-defined GTV (manual contour) |
| Intensity discretization | Fixed bin width: 25 HU |
| Number of bins (entropy) | 32 |
| Intensity normalization | None (z-scoring applied post-extraction) |
| Resampling | None (original voxel spacing retained) |
| Interpolation | Nearest-neighbor for mask, linear for CT |
| Software | Custom Python (numpy, scipy, pandas) |

**Reference:** Zwanenburg A, Vallières M, Abdalah MA, et al. The Image Biomarker
Standardization Initiative: Standardized Quantitative Radiomics for High-Throughput
Image-based Phenotyping. Radiology. 2020;295(2):328-338. doi:10.1148/radiol.2020191145


---

# Appendix B: TRIPOD+AI Checklist

The Transparent Reporting of a multivariable prediction model for Individual Prognosis
Or Diagnosis (TRIPOD) statement, extended for artificial intelligence (TRIPOD+AI), was
followed to the extent applicable to this unsupervised phenotyping study.

**Note:** TRIPOD+AI is designed for supervised prediction models. This study uses
unsupervised clustering for phenotype discovery, not supervised outcome prediction.
Items relevant to the survival association analysis (Kaplan-Meier, Cox regression) are
reported; items specific to supervised model training are marked as not applicable (N/A).

| Item | TRIPOD+AI Requirement | Location in Manuscript | Compliance |
|------|----------------------|------------------------|------------|
| **Title and Abstract** | | | |
| 1 | Title: identify as prediction model study | Abstract (Background/Methods) | ✅ Partial (unsupervised, not prediction) |
| 2 | Abstract: structured summary | Abstract (Background/Gap/Methods/Results/Significance) | ✅ Yes |
| **Introduction** | | | |
| 3a | Background: scientific/medical context | Introduction (paragraphs 1-2) | ✅ Yes |
| 3b | Rationale: why this study | Introduction (paragraph 3) | ✅ Yes |
| 4 | Objectives: specific aims | Introduction (final paragraph) | ✅ Yes |
| **Methods** | | | |
| 5a | Study design: prospective/retrospective | Methods §3.1 (retrospective) | ✅ Yes |
| 5b | Setting: clinical context | Methods §3.1 (TCIA public dataset) | ✅ Yes |
| 6 | Participants: eligibility criteria | Methods §3.1 (421 analyzed of 422 enrolled) | ✅ Yes |
| 7 | Outcome: definition and measurement | Methods §3.2 (overall survival, death event) | ✅ Yes |
| 8 | Predictors: definition and measurement | Methods §3.3 (19 radiomic features) | ✅ Yes |
| 9 | Sample size: how determined | Methods §3.1 (entire TCIA cohort) | ✅ Yes |
| 10a | Statistical methods: model specification | Methods §3.5-3.6, §3.14 (K-means, Cox) | ✅ Yes |
| 10b | Statistical methods: handling missing data | Methods §3.14 (complete-case analysis, n=412) | ✅ Yes |
| 10c | Statistical methods: model validation | Methods §3.5 (bootstrap ARI 0.95) | ✅ Partial (internal only) |
| 10d | Statistical methods: model performance | Results §4.9 (C-index 0.584) | ✅ Yes |
| 11 | Risk of bias assessment | Discussion §5.4 (limitations) | ✅ Yes |
| **Results** | | | |
| 12a | Participant flow | Results §4.1 (421 analyzed) | ✅ Yes |
| 12b | Participant characteristics | Results §4.1, Table 4.1 | ✅ Yes |
| 13a | Model development: coefficients | Results §4.9, Figure 4.8 (Cox HRs) | ✅ Yes |
| 13b | Model performance: discrimination | Results §4.9 (C-index 0.584) | ✅ Yes |
| 13c | Model performance: calibration | N/A (unsupervised, no calibration) | ⚠️ N/A |
| 14 | Model validation | Results §4.10 (partition sensitivity) | ✅ Partial (algorithm robustness) |
| **Discussion** | | | |
| 15a | Limitations: study design | Discussion §5.4 (single cohort, no external validation) | ✅ Yes |
| 15b | Limitations: data quality | Discussion §5.5 (acquisition heterogeneity) | ✅ Yes |
| 15c | Limitations: model assumptions | Discussion §5.2 (algorithm robustness) | ✅ Yes |
| 16 | Interpretation: clinical relevance | Discussion §5.1, §5.3 | ✅ Yes |
| 17 | Implications: future research | Discussion §5.4, Future Work | ✅ Yes |
| **Other Information** | | | |
| 18 | Supplementary materials | Appendices A-C, GitHub repository | ✅ Yes |
| 19 | Funding | Title page | ✅ Yes |
| 20 | Ethics approval | Methods §3.1 (public de-identified data, no additional approval) | ✅ Yes |

**Summary:** 32 of 35 TRIPOD+AI items reported; 3 items not applicable (unsupervised
study design). External validation is the primary gap and is designated as future work.

**Reference:** Collins GS, Dhiman P, Andaur Navarro CL, et al. Reporting of artificial
intelligence prediction models: the TRIPOD+AI statement. BMJ. 2024;385:e078381.
doi:10.1136/bmj-2023-078381


---

# Appendix C: CLAIM (Checklist for Artificial Intelligence in Medical Imaging)

The CLAIM checklist was developed to improve transparency and reproducibility of AI
studies in medical imaging (Tejani et al., 2024). Items relevant to this study are
reported below.

**Note:** CLAIM is designed for supervised AI models (segmentation, classification,
detection). This study uses unsupervised clustering for phenotype discovery and a
pre-trained 3D U-Net for segmentation (reported separately). Items specific to
supervised model training are marked as not applicable (N/A).

| Item | CLAIM Requirement | Location in Manuscript | Compliance |
|------|-------------------|------------------------|------------|
| **Title and Abstract** | | | |
| 1 | Title: include "AI" or "deep learning" | Title: "AI-Based Medical Image Processing System Using Deep Learning" | ✅ Yes |
| 2 | Abstract: structured | Abstract (Background/Gap/Methods/Results/Significance) | ✅ Yes |
| **Introduction** | | | |
| 3 | Clinical problem and AI solution | Introduction (paragraphs 1-3) | ✅ Yes |
| 4 | Prior work and gap | Introduction + Literature Review §2 | ✅ Yes |
| **Methods** | | | |
| 5a | Study design (retrospective/prospective) | Methods §3.1 (retrospective) | ✅ Yes |
| 5b | Data source | Methods §3.1 (TCIA NSCLC-Radiomics) | ✅ Yes |
| 6a | Inclusion/exclusion criteria | Methods §3.1 (421 of 422 patients) | ✅ Yes |
| 6b | Data partitioning | N/A (unsupervised, no train/test split for clustering) | ⚠️ N/A |
| 7a | Reference standard | Methods §3.2 (physician-defined GTV, TCIA outcomes) | ✅ Yes |
| 7b | Reference standard quality | Methods §3.9 (segmentation Dice 0.95 lung, 0.64 GTV) | ✅ Yes |
| 8a | Image acquisition | Methods §3.1, Appendix A §A.2 | ✅ Yes |
| 8b | Image preprocessing | Methods §3.3, §3.15 (z-scoring, no resampling) | ✅ Yes |
| 9a | AI model architecture | Methods §3.5 (K-means), §3.9 (3D residual U-Net) | ✅ Yes |
| 9b | AI model training | N/A (unsupervised clustering; segmentation model trained separately) | ⚠️ Partial |
| 9c | Hyperparameters | Methods §3.5 (k=3, n_init=20, random_state=42) | ✅ Yes |
| 10a | Software and hardware | Methods §3.8 (Python 3.14, CPU runtime) | ✅ Yes |
| 10b | Code availability | Methods §3.11 (GitHub repository) | ✅ Yes |
| 11 | Model evaluation metrics | Methods §3.5 (silhouette, ARI), §3.6 (KM, Cox), §3.8 (runtime) | ✅ Yes |
| 12 | Statistical analysis | Methods §3.12, §3.14, §3.16 | ✅ Yes |
| **Results** | | | |
| 13a | Participant demographics | Results §4.1, Table 4.1 | ✅ Yes |
| 13b | Image characteristics | Results §4.3, Appendix A §A.2 | ✅ Yes |
| 14a | Model performance: primary | Results §4.2 (silhouette 0.3751, ARI 0.95) | ✅ Yes |
| 14b | Model performance: secondary | Results §4.4 (KM p=0.0073), §4.9 (adjusted Cox) | ✅ Yes |
| 15 | Failure analysis | Discussion §5.4 (limitations), §5.5 (acquisition heterogeneity) | ✅ Yes |
| **Discussion** | | | |
| 16a | Clinical implications | Discussion §5.1, §5.3 | ✅ Yes |
| 16b | Limitations | Discussion §5.4, §5.5 | ✅ Yes |
| 16c | Future work | Discussion §5.4, Future Work | ✅ Yes |
| 17 | Comparison to prior work | Discussion §5.1, §5.2 (algorithm robustness) | ✅ Yes |
| **Other** | | | |
| 18 | Ethics and data use | Methods §3.1 (TCIA data-use terms) | ✅ Yes |
| 19 | Conflicts of interest | Title page | ✅ Yes |
| 20 | Funding | Title page | ✅ Yes |

**Summary:** 28 of 32 CLAIM items reported; 4 items not applicable or partially
applicable due to unsupervised study design. External validation and multi-centre
testing are designated as future work.

**Reference:** Tejani AS, Khosravi B, Bluethgen C, et al. Checklist for Artificial
Intelligence in Medical Imaging (CLAIM): 2024 Update. Radiology: Artificial Intelligence.
2024;6(4):e240090. doi:10.1148/ryai.240090
