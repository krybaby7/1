# Frontier Research Ideas: AI & the Quran

## Executive Summary

The Quran is a uniquely tractable object for computational research. It is a fixed, canonical text of precisely 6,236 verses — fully voweled, morphologically annotated, multi-modally documented (text + 32+ reciters' audio), available in ~100+ translations, and accompanied by 14 centuries of structured scholarly commentary. This combination of properties makes it one of the most information-rich religious corpora in the world. Yet the field of computational Quranic studies remains genuinely underdeveloped relative to its potential. The ideas below are graded for novelty and rigor — prioritizing research that would produce publishable, reproducible science rather than demonstration projects.

***

## 1. Computational Ring-Composition Mapping

**The gap:** Scholars such as Michel Cuypers and Raymond Farrin have argued — through painstaking manual analysis — that the Quran is organized through concentric ring compositions (chiastic structures of the form A–B–C–B'–A'), placing the thematic core of each surah at its center. This structural claim is contentious, partially validated, and essentially impossible to verify at scale through manual methods alone.[^1][^2]

**The research idea:** Build a fully automated pipeline to detect chiasm and ring composition in all 114 surahs using transformer embeddings. The approach would involve:
1. Encoding each aya as a semantic vector using a classical Arabic-tuned model (e.g., AraBERT fine-tuned on the Quranic Arabic Corpus)[^3][^4]
2. Computing pairwise verse-similarity matrices per surah and searching for symmetric palindromic similarity patterns
3. Validating discovered structures against known human-identified rings (Cuypers' work provides ground truth for ~20 surahs)[^2]
4. Extending to inter-surah rings — the hypothesis that the Quran's 114 chapters are themselves arranged concentrically around Q. 50–56[^2]

**Why it's non-gimmicky:** This is testable, falsifiable, reproducible science. A positive result would vindicate a controversial structuralist hypothesis. A negative result would quantify the limits of concentric structure and push the scholarly debate forward either way. The Quranic Arabic Corpus version 2 provides gold-standard morphological and semantic annotations as a foundation.[^4]

***

## 2. Qira'at Comparative Phonoacoustic Analysis

**The gap:** The Quran has seven canonical recitation traditions (Qira'at), each representing a distinct — but theologically legitimate — phonological variant of the text. These were transmitted orally for centuries and encode a dimension of meaning that is entirely absent from any printed edition. No study has mapped these variants in acoustic signal space at scale.[^5][^6]

**The research idea:** Use the newly released Quran-MD dataset — which includes verse-level audio from 32 distinct reciters — combined with ASR models and phoneme-level forced alignment to:[^7][^8][^9]
1. Build the first computational phonoacoustic atlas of all major Qira'at traditions
2. Measure phonological distance between traditions at each contested phoneme using mel-spectrograms and MFCC feature comparisons[^10][^11]
3. Cross-reference acoustic divergence with the Quranic Phonetic Script (QPS) system, which encodes Tajweed-relevant articulatory features at sub-phoneme resolution and achieves a phoneme error rate of 0.16%[^12]
4. Apply hierarchical clustering to ask: do the seven Qira'at form discrete acoustic clusters, or do they exist on a continuous spectrum?

**Extension:** The phonosemantic angle — whether acoustic patterns (vowel quality, consonant voicing, rhythmic structure) correlate systematically with the semantic content of verses — is a genuine open question. A study using FFT-based harmony extraction across thematic verse categories (supplication vs. warning vs. narrative) has begun to map this, but has not been done with modern deep feature encoders.[^11]

***

## 3. Triliteral Root Semantic Field Reconstruction

**The gap:** The Arabic morphological system is unique: nearly all words derive from triliteral consonantal roots, each of which anchors a semantic field. A single root like K-T-B generates *kitāb* (book), *kātib* (writer), *maktūb* (written decree), and *maktabah* (library). The entire Quranic lexicon is built from approximately 1,700 roots, with ~500 high-frequency roots accounting for ~75% of the text. This is an extraordinarily structured semantic architecture.[^13]

**The research idea:** Build a generative model of the Quranic root system using the QAMAR morphological corpus (the first fully verified, expert-reviewed morphological annotation of every word in the Quran) plus the new syntactic annotation dataset on Mendeley. Then:[^14][^15]
1. Train a GNN (Graph Neural Network) where nodes are roots and edges encode derivational, semantic, and co-occurrence relationships
2. Use graph embeddings to ask: which roots are semantically "central" vs. "peripheral"? Does the Quran's root-graph have a hub-and-spoke topology or a more distributed structure?
3. Probe whether the graph structure encodes theological priorities — i.e., whether divine-attribute roots (root ح-م-د for praise, root ع-ل-م for knowledge) occupy structurally central positions relative to roots for human action
4. Compare the Quran's root-graph to the root-graph of the pre-Islamic Arabic poetry corpus (Mu'allaqāt) to detect whether the Quran's root choices represent a genuine lexical departure or draw from the same inventory in different proportions

This is computational linguistics applied to a semantically structured system that has no close parallel in any other major language.

***

## 4. Isnad-Style Transmission Network for Quranic Qira'at

**The gap:** The isnad system — the chain of narrators that certifies the authenticity of hadith — has been computationally modeled as a social network. But the transmission chains for the Qira'at themselves (each tradition traced back through named scholars to the Companions) have never been mapped as a network and analyzed with modern graph theory.[^16][^17][^18]

**The research idea:**
1. Extract all named transmission chains for the seven Qira'at from classical works (Ibn Mujahid's *Kitāb al-Sab'a*, Al-Shāṭibī's *al-Shāṭibiyya*, and their commentaries) — this requires OCR and NER on digitized Arabic texts, which is now feasible with modern Arabic LLMs
2. Build a directed network where nodes are named transmitters (with biographical metadata from *rijāl* scholarship) and edges represent teacher-student transmission
3. Apply network centrality analysis to identify bottleneck transmitters — individuals through whom most variant traditions pass
4. Cross-reference with phonological variants: do transmitters who share a geographic origin (Kufa vs. Basra vs. Medina) cluster acoustically?

**Why it matters:** This turns a question that is currently resolved only by authority ("this reading is authentic because the chain is sound") into a falsifiable structural question that can be interrogated from multiple angles simultaneously.

***

## 5. Cross-Corpus Intertextuality Detection

**The gap:** The Quran explicitly positions itself in dialogue with the Biblical tradition — affirming, correcting, and re-narrating its stories. Scholars have identified intertextual relationships with the Hebrew Bible, the Syriac *Cave of Treasures*, various midrashim, and apocryphal Gospels. This work has been done manually for selected passages. A computational approach has been applied to the Hebrew Bible but not to the Quran-Bible-Talmud-Apocrypha constellation.[^19][^20][^21]

**The research idea:** Extend transformer-based parallel detection (the methodology validated on the Hebrew Bible using AlephBERT and E5 embeddings) to:[^19]
1. Build a unified embedding space for the Quran (Arabic + translations), the Septuagint, the Masoretic Hebrew Bible, the Syriac Peshitta, and key Second Temple literature (1 Enoch, Jubilees, *Cave of Treasures*)
2. Use cross-lingual sentence similarity to detect probable intertextual echoes that have not been flagged in the existing scholarly literature
3. Calibrate false-positive rate using known parallels (e.g., Q. 10:98 ↔ Jonah; Q. 2:125 ↔ Genesis 12–17) as ground-truth positive examples
4. Map the results as a network: which Quranic surahs are most densely connected to which pre-Islamic textual traditions?

**Important caveat:** The methodology here is detection, not interpretation. The scholarly and theological question of *why* these parallels exist — whether as affirmation, correction, or independent divine revelation — is entirely separate from the empirical detection task.

***

## 6. Diachronic Stylometric Analysis Across the Revelation Sequence

**The gap:** The Quran was revealed over approximately 23 years (c. 610–632 CE) and is ordered non-chronologically in the Uthmanic codex (broadly from longest to shortest surahs). Scholars have long identified stylistic differences between Meccan surahs (typically shorter, more rhythmically intense, eschatological) and Medinan surahs (longer, legislative, narrative). Existing NLP studies detect this Meccan/Medinan distinction at high accuracy. But the finer-grained question — does the text exhibit a continuous stylistic evolution over 23 years, or discrete shifts? — has not been computationally resolved.[^22]

**The research idea:**
1. Use the Tanzil revelation-order dataset (providing an ordered sequence of all 114 surahs with scholarly consensus on Meccan/Medinan dating) as the temporal axis[^23]
2. Compute multi-dimensional stylometric features per surah: syntactic complexity (average dependency depth from the new full syntactic annotation), lexical richness (type-token ratio), sentence length distribution, emotional valence (using transformer-based sentiment models fine-tuned on Arabic)[^24][^15][^22]
3. Apply time-series analysis to ask: are stylometric changes in the Quran continuous or punctuated? Do they correlate with documented biographical events in the Prophet's life (the Hijra, the Battle of Badr, the Conquest of Mecca)?
4. Compare the trajectory to stylometric change in extended human-authored corpora (e.g., the collected works of classical Arabic poets) to ask: is the rate and pattern of stylistic change in the Quran within or outside the range of what a single human author produces over a similar timespan?

This is rigorous, falsifiable, and sidesteps polemical interpretive questions by framing the analysis as a purely descriptive linguistic characterization — though the implications are obviously significant.

***

## 7. Multimodal Embedding for Semantic Recitation Search

**The gap:** The Quran is fundamentally an oral text. Its meaning is transmitted not only through written words but through melodic recitation, where phonetic choices (vowel length, intonation contour, maqam) carry semantic weight that no written translation can convey. There is currently no search or retrieval system that operates in the acoustic modality.[^25][^11]

**The research idea:** Build a joint text-audio embedding model that maps Quranic recitation audio and Quranic text into a shared semantic space. Concretely:
1. Use Quran-MD's 32-reciter, word-level aligned audio corpus as training data[^9][^7]
2. Train a contrastive learning model (similar to CLIP, but for text-audio pairs) where the Arabic text of a verse and its recitation from any of the 32 reciters are pulled together in embedding space
3. Build a retrieval system that accepts a recited passage (in any of the 32 styles) and returns semantically similar verses based on both acoustic and semantic features
4. Use this system to study style transfer: can a model trained on Mishary Rashid Alafasy's recitation style reproduce it faithfully for verses he has not recorded, while maintaining Tajweed correctness? (The Quran-MD paper explicitly identifies this as an open problem)[^9]

**Broader application:** The multimodal embeddings could also support accessibility research — enabling visually impaired or non-literate Quran learners to access semantic search through audio alone.

***

## 8. Hallucination Cartography in LLM Islamic Knowledge

**The gap:** General-purpose LLMs hallucinate when queried about Islamic and Quranic content. A 2025 shared task (IslamicEval 2025) specifically benchmarked 13 open-source models on Quranic and Hadith content, finding that larger models (Llama 3.1:70B, Gemma2:27B) achieve high faithfulness scores while small models produce frequent inconsistencies. RAG-based approaches reduce but do not eliminate hallucination. The *structure* of these hallucinations has not been characterized.[^26][^27][^28]

**The research idea:** Conduct a systematic study of the *type* and *distribution* of LLM hallucinations on Quranic content:
1. Build a large, stratified benchmark of 10,000+ factual Quranic queries across categories: verse citation, morphological analysis, classical tafsir attribution, fiqh derivations, biographical isnad data
2. Probe 15–20 models from 1B to 70B+ parameters, with and without RAG
3. Classify hallucinations taxonomically: wrong verse number, wrong surah, fabricated tafsir attribution, semantic paraphrase presented as verbatim, wrong morphological analysis
4. Ask: do hallucinations cluster in specific topical areas (e.g., hadith more than Quran, legal rulings more than narrative)? Do models confuse Quranic text with hadith, or with Orientalist secondary literature?

This maps the failure modes with enough precision to guide dataset construction, fine-tuning priorities, and institutional guidelines for deploying AI in Islamic scholarly contexts.

***

## 9. Cognitive-Linguistic Study of Hifz (Memorization) Mechanisms

**The gap:** fMRI studies have shown that Quran memorization simultaneously activates the prefrontal cortex, hippocampus, temporal lobes, cerebellum, and motor cortex — making it one of the most globally integrating neural activities measured. Alpha and theta brainwave enhancement from Quranic recitation has been measured via EEG, with effects comparable to meditation and distinct from music listening. Elevated BDNF (a key neuroplasticity protein) has been found in hafiz populations. But the *linguistic mechanism* through which non-Arabic-speaking memorizers (who memorize phonetically without comprehension) acquire implicit sensitivity to Classical Arabic syntax remains poorly understood.[^29][^30][^31][^32]

**The research idea:** Use computational methods to study what information hifz encodes, without requiring brain imaging. Concretely:
1. Administer a sequence of acceptability-judgment tasks to three groups: native Arabic speakers, hafiz non-Arabic speakers, and non-hafiz non-Arabic speakers. Stimuli would be Quranic verses with grammatically manipulated anomalies at varying depths (surface phonology, morphological agreement, long-distance syntactic dependencies)
2. Use the syntactic dependency tree annotations in the new Quranic dataset to generate systematic grammatical violations at controlled depth[^15]
3. Compare sensitivity profiles: which class of violations do hafiz detect implicitly?
4. Model the memorization process as a next-token prediction task on a character-level language model to estimate what statistical regularities a memorizer could in principle extract from phonetic exposure alone — providing a computational lower bound on the implicit grammatical knowledge that hifz makes available

This bridges neuroscience, cognitive linguistics, and computational modeling without requiring expensive brain imaging.

***

## 10. Quran-Grounded Ethical Alignment Framework for Arabic LLMs

**The gap:** AI alignment research has largely developed value frameworks derived from Western philosophical traditions (utilitarianism, deontology, human rights discourse). There is an emerging literature on Quranic ethical principles — Tawhid (unity), Khilafah (stewardship), 'Adl (justice), Amanah (trustworthiness) — and their relevance to AI governance. But this work remains programmatic; no one has operationalized these concepts as a *training signal* or evaluation benchmark.[^33][^34]

**The research idea:**
1. Construct a structured dataset of ethical dilemmas and their resolutions derived from classical fiqh literature and Quranic-ethical commentary, covering the domains where AI governance is most contested: privacy/surveillance, autonomous decision-making, resource allocation, attribution of responsibility
2. Use the Quran + classical tafsir (Al-Tabari, Ibn Kathir, Al-Qurtubi, Al-Sa'di) as the primary source, with ijtihad-based scholarly extension for novel cases[^35]
3. Fine-tune a mid-sized Arabic LLM on this dataset and evaluate it on adversarial prompts that probe for value drift
4. Measure whether models trained on this dataset produce responses that are rated by qualified scholars as more consistent with Islamic ethical principles than baseline models, *and* whether the ethical calibration generalizes to cases not in the training set

**Why this is research, not product-building:** The scientific question is whether Quranic ethical principles can be operationalized consistently enough to serve as a training signal, or whether the interpretive diversity of Islamic jurisprudence makes this impossible — which would itself be an important finding.

***

## Cross-Cutting Methodological Observations

Several of these research ideas share common infrastructure requirements:

| Resource | Current Status | Gap |
|---|---|---|
| Morphological corpus (QAMAR) | Complete, expert-verified[^14] | Needs wider community adoption |
| Syntactic annotations | First complete version released 2025[^15] | Needs validation benchmarks |
| Multimodal audio dataset (Quran-MD) | 32 reciters, word-level aligned[^7] | Needs Qira'at-specific metadata |
| Semantic knowledge graph | Prototype (Quranic Arabic Corpus v2)[^4] | Incomplete; needs GNN integration |
| Classical tafsir corpus | Partially digitized via OpenITI[^36] | No standardized NLP annotation |
| Hallucination benchmark | IslamicEval 2025 shared task[^27] | Limited coverage, English-biased |

The single highest-leverage infrastructure investment would be a fully annotated, multi-layered, publicly available Quranic research corpus that integrates morphology, syntax, semantics, audio, and inter-textual links in a unified format — analogous to what PropBank is for English or what TIGER is for German. Several of the research ideas above would become far more tractable once such a resource exists.

***

## What to Avoid

A few research directions appear productive but are, on closer inspection, either already well-worked or methodologically weak:

- **Tajweed correction apps** — already at >97% accuracy using LSTM/CNN models and saturated as a research problem[^6]
- **Topic modeling of Quranic themes** — LDA and K-means clustering have been applied to every major surah; this literature is mature[^37][^38]
- **Quran translation quality metrics** — BLEU/ROUGE-based evaluation of machine translation is standard and well-documented; new contributions require novel evaluation frameworks, not metric replication[^39]
- **Numerical miracle analysis** — while statistically interesting in isolated cases, the broader research program relies on post-hoc pattern selection, which is methodologically fragile and unlikely to yield peer-reviewed publication in respected computational linguistics venues[^40][^41]

The ideas above — ring composition mapping, qira'at phonoacoustics, root semantic graphs, transmission network analysis, and cognitive hifz modeling — are genuinely open, technically tractable, and likely to produce findings that matter both to the scholarly community and to the 2 billion people for whom this text is central.

---

## References

1. [Ring Theory: the Quran's Structural Coherence](https://www.islam21c.com/scripture/ring-theory-the-qurans-structural-coherence/) - In ring compositions there must be a correspondence between the beginning and the end. It is structu...

2. [Ring compositions and chiastic structures in the Quran](https://www.reddit.com/r/AcademicQuran/comments/1qi8lzo/ring_compositions_and_chiastic_structures_in_the/) - Basically, these two papers argue that much of the Quran consists of ring compositions and chiastic ...

3. [A New Perspective on the Language of the Qur'an through ...](https://spsjournal.com/index.php/pub/article/view/42) - (2025). Multi-Dimensional NLP Analysis of the Quran: Structure, Semantics, and Emotion across Qirāʾā...

4. [Quranic Arabic Corpus Version 2](https://github.com/kaisdukes/quranic-corpus) - The detailed linguistic data in the corpus was generated by artificial intelligence (AI), and then r...

5. [Quran Recitation Recognition using End-to-End Deep ...](https://arxiv.org/pdf/2305.07034.pdf) - 5041, taken from [12], the Holy Quran has seven main reading modes, known as "Qira'at," which are ac...

6. [An Intelligent Framework Based on Deep Learning for ...](https://onlinelibrary.wiley.com/doi/10.1155/2023/5541699) - There are seven famous recitation styles known as “Qira'at” of Al-Quran. Among these seven “Qira'at”...

7. [A Fine-Grained Multilingual Multimodal Dataset of the Quran](https://arxiv.org/html/2601.17880v1) - It enables and promotes future work in cutting-edge computational applications at the intersection o...

8. [Quran-MD: A Fine-Grained Multilingual Multimodal Dataset of ... - arXiv](https://arxiv.org/abs/2601.17880) - Abstract:We present Quran MD, a comprehensive multimodal dataset of the Quran that integrates textua...

9. [[PDF] QURAN-MD: A Fine-Grained Multilingual Multimodal Dataset of the ...](https://openreview.net/pdf?id=NQ6er5I4PK) - We present QURAN-MD, a comprehensive multimodal dataset of the Quran that integrates textual, lingui...

10. [Theoretical and Applied Technological Science Review](https://kmf-publishers.com/tatscr-250303/) - Furthermore, the study incorporates recitation analysis by utilising audio-based AI models to examin...

11. [Investigation and analysis of the rhythm of the verses ...](https://qcc.quran.ac.ir/article_216966_en.html) - This study introduces a novel interdisciplinary approach for analyzing the content of the Holy Quran...

12. [Quran Phonetic Script (QPS) Overview](https://www.emergentmind.com/topics/quran-phonetic-script-qps) - QPS is a specialized two-layer phonetic formalism that encodes both Arabic letters and critical arti...

13. [Learn More than 500 Arabic Nouns Painlessly with Their ...](https://thequran.love/2026/02/25/learn-hundreds-of-arabic-nouns-painlessly-with-their-three-lettered-roots/) - At the center of this system is the triliteral root—the jadhr—a foundational set of three radical co...

14. [QAMAR: A New Fully Verified and Accurate Quranic Arabic ...](https://aclanthology.org/2026.abjadnlp-1.38.pdf) - Several Quranic morphological corpora have been developed to support Arabic lin- guistic analysis an...

15. [Quranic - Mendeley Data](https://data.mendeley.com/datasets/rk96pn66m4/1) - This Quranic dataset addresses the critical need for comprehensive, computationally accessible lingu...

16. [The Social and Oral Structure of Isnad (Chain of Transmission )](https://www.lastprophet.info/the-social-and-oral-structure-of-isnad-chain-of-transmission-who) - The more than 1400 year-old social network of hadith (sayings of the Prophet) scholars is known trad...

17. [A Novel Methodology for Topic Identification in Hadith](https://ceur-ws.org/Vol-3643/paper12.pdf) - The. Isnad, displayed in regular font, represents a lineage of oral transmission, offering clues abo...

18. [Using Isnād-cum-Matn Analysis to Verify the Authenticity of ...](https://www.academia.edu/165800848/Using_Isn%C4%81d_cum_Matn_Analysis_to_Verify_the_Authenticity_of_the_Transmission_Process_of_Single_Strands) - Isnād-cum-matn analysis (ICMA) has been employed in Western academic hadith studies for over three d...

19. [Computational Detection of Intertextual Parallels in Biblical ...](https://arxiv.org/html/2506.24117v1) - These findings indicate that pre-trained models can enhance the efficiency and accuracy of detecting...

20. [(PDF) Intertextuality in Qur'anic Studies: Ulum al-Qur'an ...](https://www.academia.edu/122614819/Intertextuality_in_Qur_anic_Studies_Ulum_al_Quran_Perspective_on_Utilization_of_the_Bible_in_Quranic_Interpretation) - In contemporary Qur'anic studies, a polemic has emerged regarding the use of the Bible as a referenc...

21. [The Qur'an's Engagement with Christian and Jewish ...](https://yaqeeninstitute.org/read/paper/the-qurans-engagement-with-christian-and-jewish-literature) - The Qur'an engages with the Bible and Torah in what is known as "intertextuality". How does the Qur'...

22. [Multi-Dimensional NLP Analysis of the Quran](https://ejournal.um.edu.my/index.php/quranica/article/download/62569/18640/174266) - Its complex structure, with rich morphology, varied syntax, and unique rhetorical features, makes it...

23. [Revelation Order - Tanzil Documents](https://tanzil.net/docs/revelation_order) - The chronological order of suras (ie, the order in which quran suras are revealed to the holy prophe...

24. [Emotional Typology in the Qur'an: A Comparative Study Based on ...](https://iqs.sbu.ac.ir/article_105074.html) - This study explores the emotional landscape of the Qur'an through the lens of Plutchik's psychologic...

25. [Phonetic Effect on the Semantic and Interpretive ...](https://journals.bilpubgroup.com/index.php/fls/article/view/7816) - This study provides a comprehensive exploration of how phonetic elements and phonetic harmony influe...

26. [A Study of 13 Open-Source Large Language Models](https://arxiv.org/html/2503.16581v1) - This study builds upon these works by benchmarking open-source LLMs using the RAG framework to addre...

27. [BurhanAI at IslamicEval 2025 Shared Task: Combating ...](https://aclanthology.org/2025.arabicnlp-sharedtasks.69.pdf) - We benchmarked this approach against large rea- soning models with access to a code interpreter, sho...

28. [The EMAN Framework for Mitigating GPT Hallucinations](https://www.scitepress.org/Papers/2025/133128/133128.pdf) - Customized AI models, developed using tools like GPT Builder to source information from authoritativ...

29. [How Quranic Engagement Shapes the Brain](https://nuraishahibrahim.com/2025/08/23/faith-as-intrinsic-motivation/) - Memorizing the Quran stimulates the production of Brain-Derived Neurotrophic Factor (BDNF), a crucia...

30. [A review of the holy Quran listening and its neural correlation ...](https://pmc.ncbi.nlm.nih.gov/articles/PMC9791337/) - Collectively, evidence suggests that listening to rhythmic Quranic verses activates similar brain re...

31. [Quran Memorization and Neuroscience: What Hifz Changes](https://www.thealphazed.com/blog/quran-memorization-neuroscience-kids-brain) - Research shows that melody-based learning (which the Quran is) creates 50% stronger memory encoding ...

32. [A. Saleem PhD thesis.pdf - -ORCA - Cardiff University](https://orca.cardiff.ac.uk/id/eprint/75307/1/A.%20Saleem%20PhD%20thesis.pdf) - The purpose of this study is to investigate if memorization of the Quran by non-. Arabic speaking me...

33. [Artificial Intelligence and the Quran: Ethical Boundaries in ...](https://www.islamicreligious.com/index.php/Journal/article/view/186) - The article proposes that Quranic ideals provide a spiritual, justice-based platform to make AI comp...

34. [How Artificial Intelligence Aligns with Islamic Principles](https://awqafafrica.org/technology-post/) - In integrating AI within an Islamic context, it becomes crucial to ensure adherence to ethical princ...

35. [[PDF] A Critical Comparative Study of ChatGPT and Classical Tafsir](https://jurnal.stiq.assyifa.ac.id/alfahmu/article/download/641/123) - This study aims to evaluate the accuracy and feasibility of using ChatGPT in interpreting the Qur'an...

36. [Digital Humanities and the Future of Islamic Studies](https://www.al-sidrah.com/2588-2/?print=print) - This paper explores the current state and future potential of Digital Humanities in Islamic studies,...

37. [Digital Quran Computing Algorithms and Applications](https://www.ijci.zu.edu.eg/index.php/ijci/article/view/106) - The paper contributes to digital Quranic studies by providing reproducible frameworks for thematic a...

38. [Digital Quran Computing Algorithms and Applications](https://www.ijci.zu.edu.eg/index.php/ijci/article/download/106/91/224) - The computational analysis of the Quran presents unique challenges due to its linguistic complexity,...

39. [Holy Quran-Italian seq2seq Machine Translation with ...](https://comeval.scu.eg/uploads/11075/11075_3_103121_2024-02-02_08;00.pdf) - One of the biggest challenges in the field of Arabic machine translation [65] is the translation of ...

40. [(PDF) Mathematical Analysis of the Basmalah: The 19-Letter Divine ...](https://www.academia.edu/143758200/Mathematical_Analysis_of_the_Basmalah_The_19_Letter_Divine_Formula_in_the_Quran_A_Comprehensive_Study_of_Multi_Layered_Numerical_Patterns) - The Basmalah consists of 19 letters, establishing a foundational numerical significance in the Quran...

41. [Statistical Validation of 19-Letter Verses in the Quran - IIUM Journals](https://journals.iium.edu.my/al-burhan/index.php/al-burhan/article/view/392) - Quranic verses show a non-random distribution of letter counts, suggesting underlying structural or ...

