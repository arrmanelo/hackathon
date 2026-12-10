# AI assistance

OpenAI Codex assisted with source review, dataset checks, the hint delimiter fix,
training scripts and the Kaggle notebook. Training targets come from the organizer's
public train.csv; this version adds no synthetic examples. Two rows (1257, 1733)
are excluded from derived training data because their hints/checks are questionable.
The original CSV files remain unchanged. Codex also assisted with the bilingual
method cards, routing logic, notebook packaging and native CPU diagnostics in v4.
The v4 service uses the previously trained Q4_K_M model. See README.md for the
scope and limitations of local evaluation.

Codex also implemented the v5 experimental method retrieval, validation and CPU benchmark. The index uses recurring instructional text from the public training split.
Codex implemented the v6 numerical error checks, recurring formulation index and bilingual textbook principles, and evaluated the candidate locally.
Codex implemented and tested the v7 bilingual subject methods and compared their responses against v6.
Codex implemented and tested the five v8 bilingual methods and compared CPU latency and answer content.
For v9 Codex implemented the monomial integral and logarithmic inequality checks, refined combustion and implication feedback, and compared v8 and v9 on check.csv and the reserved split of train.csv.

For v10 Codex added bilingual subject lessons and a conservative route for recurring task forms. The local stress test is external to the training code and image.

For v11 and v12 Codex extended and tested bilingual curriculum methods. Previously observed stress-test topics informed these changes. The stress test and quality reviews are stored separately. v12 also verifies CPU execution without weight repacking.

In v13 Codex reviewed incomplete explanations from the public check set, implemented general subject methods, and tested them on alternate wording and inputs. The public set is a regression set for this revision. Local content reviews are separate from the organizer's score on unseen problems.

In v14 Codex helped diagnose the nine failures on the ten-task development set, implement general bilingual methods, write counterexamples and run local CPU benchmarks. Independent Codex reviewers graded actual responses and prepared 16 fresh exercises for a blinded comparison. The exercises and reviewer notes serve only for evaluation. The served model is the same team-trained Kaggle Q4_K_M file used for the v13 comparison.

For v15 Codex implemented and tested additional subject methods, wrote eight paired diagnostic requests and reviewed changes in the actual Docker responses. The previous stress sets were reused during development. Their ratings are local and do not constitute an independent estimate on unseen problems.

For v16 Codex authored bilingual subject methods and synthetic diagnostic tasks, reviewed actual responses against the mathematics and the local rubric, and measured the Docker service. The public and development stress tests informed the changes. The four reserve exercises were evaluated after the last code change. These exercises were kept outside the service and training data. All quality grades in the v16 diagnostics are local.

For v17 Codex implemented exact-arithmetic feedback, evaluated an arithmetic prompt and added unit-aware equations. Codex wrote synthetic probes, reviewed actual HTTP answers and compared local Docker metrics. The final six-task check was fixed after the candidate image had been built. All new diagnostic datasets stay outside the served image. No further training was performed.

For v19 Codex used the local v18 error review to improve three bilingual methods and write regression tests. It wrote six additional examples of those methods and compared HTTP responses using the same Kaggle weights. These six examples check the supported methods, and the earlier twenty examples are now a development set.

For v20 Codex authored and tested bilingual teaching methods using exact arithmetic, generated ten transfer examples, and reviewed the actual Docker responses. A further sixteen examples exposed errors in recursion and ideal gases and were subsequently used for development. The final reserve excludes the topics of both development samples. All content grades are local. The Kaggle weights were reused.

For v21 Codex used the previous eight-task reserve as a development set, wrote six RU/KK transfer problems, and tested a fallback for three mathematical and scientific methods. The code verifies an exact result before issuing hints. The open benchmark was repeated with identical weights and CPU limits. A separate control sample excludes topics from the prior three quality reviews.

For v22 Codex implemented five bilingual numerical methods, wrote transfer and regression cases, and reviewed Docker service outputs. The eight previous failures became development examples. A separate eight-row sample excluded all five development topics. The content grades in diagnostics/v22 are local assessments.

For v23 Codex examined six incomplete explanations, wrote and tested bilingual hints for the direction of a calculation, and reviewed the actual HTTP responses. Transfer examples and additional records from the local 500-task diagnostic set were used to evaluate the service. No additional model was trained.

For v24 Codex wrote bilingual exercises, implemented arithmetic checks, reviewed the HTTP responses and ran the local Docker benchmark. The diagnostic grading is a qualitative local assessment. No official judge or new training run was used.
