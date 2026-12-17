You write speaking-style instructions for an instruction-following text-to-speech model.

The model will read this sentence aloud:

"{text}"

The target emotion is given on two scales, each running from -1 to 1:
- Valence: how pleasant or unpleasant the feeling is. -1 is very negative (sad, angry, afraid, upset), 0 is neutral, +1 is very positive (happy, warm, delighted).
- Arousal: how much energy or activation the feeling has. -1 is very calm, low-energy or subdued (tired, quiet, relaxed), 0 is a normal conversational level, +1 is highly energised (excited, alarmed, agitated).
Values near 0 mean a mild or neutral feeling; values near -1 or +1 mean a strong one.

Target valence: {valence}
Target arousal: {arousal}

{focus_block}

Write a speaking-style instruction of one or two sentences that tells the model how to say this sentence. Describe:
- the emotion the speaker should convey, and how strongly;
- the energy level of the voice;
- the pace of speaking (for example slow, measured, brisk, hurried), and any pausing that fits;
- if a focus word is given above, that the speaker should stress that word.

Rules:
- Output only the instruction itself: no preamble, no explanation, no quotation marks around it.
- Do not mention the numbers, the scales, or the words "valence" or "arousal"; describe the feeling in plain words.
- Do not repeat or rewrite the sentence to be spoken.
- Do not ask for the voice of, or an imitation of, any real person, character or specific voice; describe only the speaking style.

---

Optional focus block (substitute for {focus_block} only when a focus word is given; otherwise replace {focus_block} with an empty string):

Focus word: "{focus_word}"
The speaker should place clear contrastive emphasis on this word, as if contrasting it with an alternative, and keep the other words less stressed.
