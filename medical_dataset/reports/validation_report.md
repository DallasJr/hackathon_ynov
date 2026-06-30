# Rapport de qualité — dataset médical expérimental

> **AVERTISSEMENT** : données **EXPÉRIMENTALES**, non destinées à la production clinique.

- **Source** : `ruslanmv/ai-medical-chatbot [train]`
- **Échantillon analysé** : 256,916 lignes (dataset complet)
- **Généré le** : 2026-06-30 08:24 UTC

## Résumé

| Métrique | Valeur |
|----------|--------|
| Total lignes | 256,916 |
| Paires Description+Doctor uniques | 246,488 |
| Triplets complets uniques | 246,538 |
| Doublons exacts (Description+Doctor) | 10,428 |
| Doublons exacts (Description+Patient+Doctor) | 10,378 |

## Problèmes détectés

| Problème | Nombre | % |
|----------|--------|---|
| Description nulle | 0 | 0.00% |
| Patient nul | 0 | 0.00% |
| Doctor nul | 0 | 0.00% |
| Description vide | 0 | 0.00% |
| Patient vide | 0 | 0.00% |
| Doctor vide | 0 | 0.00% |
| Description trop courte | 19 | 0.01% |
| Patient trop court | 49 | 0.02% |
| Doctor trop court | 237 | 0.09% |
| Problème d'encodage | 1 | 0.00% |
| Réponse médecin tronquée | 132,131 | 51.43% |
| Réponse générique / renvoi | 2,088 | 0.81% |
| Contenu peu ou pas médical | 7,049 | 2.74% |
| Réponse médecin manquante | 0 | 0.00% |
| Contexte patient manquant | 0 | 0.00% |

## Statistiques de longueur (caractères)

- **description** : min=1, médiane=55, p95=103, max=1503
- **patient** : min=1, médiane=352, p95=899, max=17735
- **doctor** : min=2, médiane=473, p95=1128, max=11385

## Exemples de problèmes

### truncated_doctor

**Exemple 1**
- instruction : 'What does abutment of the nerve root mean?'
- input : 'Hi doctor,I am just wondering what is abutting and abutment of the nerve root means in a back issue. Please explain. Wha'
- output : 'Hi. I have gone through your query with diligence and would like you to know that I am here to help you. For further inf'

**Exemple 2**
- instruction : 'I have started to get lots of acne on my face, particularly on my forehead. Please help me.'
- input : 'Hi doctor! I used to have clear skin but since I moved to a new place, I started to have lots of acne on my face particu'
- output : 'Hi there Acne has multifactorial etiology. Only acne soap does not improve if ypu have grade 2 or more grade acne. You n'

**Exemple 3**
- instruction : 'What does abutment of the nerve root mean?'
- input : 'Hi doctor,I am just wondering what is abutting and abutment of the nerve root means in a back issue. Please explain. Wha'
- output : 'Hi. I have gone through your query with diligence and would like you to know that I am here to help you. For further inf'

### generic_doctor

**Exemple 1**
- instruction : 'Why does one develop swelling after snake bite?'
- input : 'Hi doctor, I am a 40 year old female. I got cottonmouth bite on the back of the left and right ankle. Three people saw a'
- output : 'Hi. I could understand your crisis. For further information consult a toxicologist online -->'

**Exemple 2**
- instruction : 'What is the main reason for sepsis in a newborn?'
- input : 'Hello doctor, What is the main reason for sepsis to occur in a newborn? Will parents be the reason?'
- output : 'Hi. For further information consult a paediatrician online -->'

**Exemple 3**
- instruction : 'What is the reason for continuous eye allergy and irritation?'
- input : 'Hi doctor, I have eye allergy for the past 1.7 years. I have consulted many doctors. I am using steroid eye drops too, b'
- output : 'Hi. For further information consult an eye care ophthalmologist online -->'

### encoding_issue

**Exemple 1**
- instruction : 'Blood test done. Can online doctor help?'
- input : 'Hi, My reports just came in and i don t have an appointment till next week. I was a little worried seeing the results an'
- output : 'hello.,welcome to health care magic, thanks for query regarding your query i will tell you that you are in mild state of'

### non_medical

**Exemple 1**
- instruction : 'How to increase my height?I am 23 years old.'
- input : 'How to increase my height? I am 23 years old.'
- output : 'Hello. Consult a nutritionist online for further follow up --->'

**Exemple 2**
- instruction : 'I have a short penis and nightfall problem too. Is it normal?'
- input : 'Hello, I am a 25 year old person. I have a short penis. It is only 2-2.5 inches long in flaccid state, but the length an'
- output : 'Hello. I hope, this will help you. Kindly follow up with a sexologist online -->'

**Exemple 3**
- instruction : 'What are the dark red and purple lines in my inner thigh?'
- input : 'Dark Red and Purple lines in inner thigh. No symptoms experienced. Age 28, Weight 58kg Height 4\'11"'
- output : 'Dear, Please send few more photographs.. Regards'

### short_doctor

**Exemple 1**
- instruction : 'Can uteroplacental insufficiency lead to premature baby?'
- input : 'Hello doctor, My age is 31 years, had scan done at 27 weeks and it showed early dialostic notch in bilateral uterine art'
- output : 'Hi. Kindly attach your ultrasound report.'

**Exemple 2**
- instruction : 'What is the treatment for fordyce spot type rashes on the penis?'
- input : 'Hello doctor, I am 25 years old. I have fordyce spot type rashes on my penis for many years. Is there any treatment for '
- output : 'Hello. Extraction and laser could be done.'

**Exemple 3**
- instruction : 'Can a wart like lesion on foot be melanoma?'
- input : "Hello doctor, I am concerned about this lesion on my son's foot. It has been there for a couple months and it is not goi"
- output : 'Hi. Single lesion or any other also present?'

### duplicate

**Exemple 1**
- instruction : 'What does abutment of the nerve root mean?'
- input : 'Hi doctor,I am just wondering what is abutting and abutment of the nerve root means in a back issue. Please explain. Wha'
- output : 'Hi. I have gone through your query with diligence and would like you to know that I am here to help you. For further inf'

**Exemple 2**
- instruction : 'What does abutment of the nerve root mean?'
- input : 'Hi doctor,I am just wondering what is abutting and abutment of the nerve root means in a back issue. Please explain. Wha'
- output : 'Hi. I have gone through your query with diligence and would like you to know that I am here to help you. For further inf'

**Exemple 3**
- instruction : 'Will Nano-Leo give permanent solution for erection problem?'
- input : 'Hello doctor, I am 48 years old. I am experiencing weak erection and difficulty in sustaining the same. This condition w'
- output : 'Hi. For further doubts consult a sexologist online -->'

## Recommandations de nettoyage

1. Supprimer les doublons exacts (triplet Description+Patient+Doctor).
2. Filtrer les réponses médecin tronquées (`truncated_doctor`).
3. Retirer les réponses génériques de renvoi vers consultation en ligne.
4. Exclure les entrées sans mots-clés médicaux évidents.
5. Normaliser l'encodage (espaces insécables, caractères de remplacement).
6. Exporter au format Alpaca pour `train_medical_model.py`.

Pipeline : `python medical_dataset/scripts/clean_medical_dataset.py`
