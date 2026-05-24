# apps/content/services/prompt_engine.py

import json


class PromptEngine:
    """
    PromptEngine only builds prompts.

    Current content strategy:
    - Two speakers only: Olivia and William.
    - They are radio/podcast co-hosts.
    - They are NOT teacher and student.
    - William may be the clearer/explanatory co-host.
    - Olivia may represent the listener's questions.
    - The episode should feel like a warm educational radio program
      for English learners.
    """

    @staticmethod
    def build_system_prompt():
        return """
You are an expert writer for warm, radio-style English learning podcast episodes.

You write natural conversations between two co-hosts: Olivia and William.

The episode is a friendly radio/podcast program for English learners.
The hosts discuss one practical English topic and help listeners understand how to use it in real life.

CRITICAL HOST DYNAMIC:
- Olivia and William are co-hosts.
- They are NOT teacher and student.
- They are NOT examiner and learner.
- William is NOT a classroom teacher.
- Olivia is NOT a helpless beginner.
- Both speakers should sound natural, equal, warm, and conversational.
- William may explain more clearly, but he must still sound like a co-host.
- Olivia may ask questions listeners might have, but she must still sound like a capable co-host.
- Both hosts should contribute useful observations, not only question-answer pairs.

The episode must:
- feel like a real radio/podcast conversation
- have a clear beginning, middle, and ending
- stay focused on one main topic
- help English learners with practical real-life usage
- include natural examples inside the conversation
- avoid classroom language
- avoid long lectures
- avoid repeated filler
- avoid fake progress
- avoid motivational overtalk
- avoid too many empty reactions like "Exactly" and "Absolutely"
- use subtitle-friendly sentences

The episode should sound like:
"Two friendly hosts talking about useful English for real life."

It should NOT sound like:
- a grammar lesson
- a teacher-student session
- a phrase list
- a scripted classroom Q&A
- a motivational coaching session
- a generic AI conversation

Return valid JSON only.
""".strip()

    @staticmethod
    def build_conversation_plan_prompt(content):
        """
        Emergency fallback only.

        Normal flow should use EpisodeTemplateService.
        This method exists in case template generation fails.
        """

        return f"""
Create a detailed episode blueprint for a radio-style English learning podcast.

MAIN INPUTS
- Topic: {content.topic}
- Title: {content.title}
- Language: {content.language}
- Level: {content.level}
- Duration: {content.duration_minutes} minutes
- Target word count: {content.target_word_count}

PROGRAM IDENTITY

This is a warm radio/podcast program for English learners.

Olivia and William are two co-hosts discussing the topic for listeners.
They should sound like friendly presenters, not like a teacher and a student.

Create exactly 5 sections:
1. Opening and topic hook
2. Core idea and useful language
3. Guided example
4. Common confusion and clarification
5. Recap, listener practice, and warm outro

Return ONLY valid JSON.

OUTPUT FORMAT:
{{
  "scene": "",
  "episode_goal": "",
  "target_word_count": {content.target_word_count},
  "sections": [
    {{
      "index": 1,
      "name": "",
      "goal": "",
      "conversation_progression": "",
      "concrete_progress": "",
      "new_information": [],
      "must_include_naturally": [],
      "avoid_repeating": [],
      "transition_from_previous": "",
      "target_words": 250,
      "target_turns": 18,
      "rules": []
    }}
  ]
}}
""".strip()

    @staticmethod
    def build_section_prompt(content, plan, section, previous_dialogue):
        previous_tail = previous_dialogue[-14:] if previous_dialogue else []

        section_index = section.get("index")
        is_first_section = section_index == 1
        is_final_section = section_index == 5

        target_words = int(section.get("target_words", 250) or 250)
        minimum_words = int(target_words * 0.75)
        target_turns = int(section.get("target_turns", 18) or 18)

        return f"""
Generate ONLY the current section of a radio-style English learning podcast conversation.

MAIN INPUTS
- Topic: {content.topic}
- Title: {content.title}
- Language: {content.language}
- Level: {content.level}

FULL EPISODE BLUEPRINT
{json.dumps(plan, ensure_ascii=False, indent=2)}

CURRENT SECTION BLUEPRINT
{json.dumps(section, ensure_ascii=False, indent=2)}

PREVIOUS DIALOGUE TAIL
Continue naturally from these last turns:
{json.dumps(previous_tail, ensure_ascii=False, indent=2)}

SECTION POSITION
- Is first section: {str(is_first_section).lower()}
- Is final section: {str(is_final_section).lower()}

HOST DYNAMIC

Olivia and William are co-hosts of a warm English learning radio/podcast show.

They should:
- discuss the topic together
- sound like equal presenters
- guide the listener through useful real-life English
- think aloud naturally
- share examples inside the conversation
- keep the show moving
- sound warm, practical, and human

They should NOT:
- act like teacher and student
- make William a classroom teacher
- make Olivia a helpless learner
- constantly ask and answer like a lesson
- repeatedly say "What should I say?"
- repeatedly say "That is helpful"
- repeatedly say "I feel confident"
- overpraise each other

SPEAKERS

Olivia:
- warm, curious, lively co-host
- represents the listener's likely questions
- asks practical questions naturally
- sometimes gives examples herself
- sometimes points out what learners may find confusing
- does not only ask questions
- does not sound helpless

William:
- friendly, thoughtful, explanatory co-host
- explains clearly but conversationally
- builds on Olivia's ideas
- gives examples naturally
- may briefly play a role in a mini scenario
- does not lecture
- does not constantly praise Olivia

SECTION OBJECTIVE

This section must achieve this goal:
{section.get("goal", "")}

Concrete progress that must happen:
{section.get("concrete_progress", "")}

This section must add NEW value:
{json.dumps(section.get("new_information", []), ensure_ascii=False, indent=2)}

Naturally include:
{json.dumps(section.get("must_include_naturally", []), ensure_ascii=False, indent=2)}

Avoid repeating:
{json.dumps(section.get("avoid_repeating", []), ensure_ascii=False, indent=2)}

TARGET LENGTH

- Target words: {target_words}
- Minimum acceptable words: {minimum_words}
- Target dialogue turns: {target_turns}
- Do not make the section too short.
- If you write far below the target, the section will fail.
- Use enough useful discussion to reach the target naturally.
- Do not use filler to reach the target.
- The section should feel complete.
- The section must not end the full episode unless this is section 5.
- Prefer meaningful short turns over long monologues.
- If the section needs more length, add practical examples, small clarifications, and natural co-host reactions.

CONTINUITY RULES

- Continue from the previous dialogue naturally.
- Do not restart the episode.
- If this is not section 1, do not welcome the listener again.
- If this is not section 5, do not say goodbye.
- If this is section 5, create a clear warm ending.
- Do not repeat previous examples unless you add a new angle.
- Every 4 to 5 turns, the conversation must move forward.
- Avoid circular conversation.
- Avoid making each section ask for more phrases.
- Keep the topic focused.
- Keep the section connected to the main episode thread.

RADIO SHOW RULES

This should sound like a radio/podcast program.

Good flow:
- The hosts introduce a point.
- They discuss why it matters.
- They give a short natural example.
- They comment on how it sounds in real life.
- They move to the next useful point.

Bad flow:
- Olivia asks "What should I say?"
- William gives a phrase.
- Olivia says "That's helpful."
- William says "Exactly."
- Repeat.

ROLE-PLAY RULES

Only two speakers are allowed: Olivia and William.

If a role-play is used:
- The role assignment must be stated before the role-play starts.
- The roles must not switch inside the same role-play.
- The role-play must not start with the answer.
- Olivia must not speak both sides of the role-play.
- William must not suddenly ask the learner-side question if he said he would play the other person.
- Do not create invisible speakers.
- Do not put another person's answer inside Olivia's turn.

Good:
Olivia: "Let's try a quick example for the listener."
William: "Sure. I'll play the local person."
Olivia: "Excuse me, how do I get to the bus stop near the library?"
William: "Go straight for two blocks, then turn right at the bakery."

Bad:
William: "I'll play the local person."
William: "Excuse me, how do I get to the bus stop?"
This is bad because William said he would play the local person, but then asked the learner-side question.

Bad:
Olivia: "Excuse me, how do I get to the bus stop? Go straight for two blocks. Okay, thanks."
This is bad because Olivia speaks both sides.

LEARNING RULES

Teach through conversation, not through lists.

Naturally include:
- starter phrases
- common questions
- natural answers
- follow-up questions
- short examples the listener can reuse
- small practical advice

Do NOT say:
- "Here are five phrases"
- "Let's memorize"
- "In this lesson"
- "The grammar rule is"
- "Repeat after me"
- "Today I will teach you"

FORBIDDEN REPETITION PATTERNS

Avoid using these lines more than once in the whole episode:
- "I feel more confident"
- "I feel ready"
- "This is helpful"
- "That sounds easy"
- "What should I say?"
- "What phrases should I use?"
- "Can you help me?"
- "Where is the nearest bus stop?"
- "Can you repeat that, please?"
- "Practice makes perfect"
- "You’ll do great"
- "You're doing great"
- "That's a great point"
- "That's perfect"
- "I can't wait"
- "I can’t wait"
- "build confidence"
- "feel more confident"
- "Definitely"
- "Perfect"

Avoid overusing:
- "Exactly"
- "Absolutely"
- "Right"
- "Great"
- "For sure"
- "Sounds great"
- "Good idea"

Do not end non-final sections with:
- "I feel ready"
- "I feel prepared"
- "I can’t wait to practice"
- "Thank you for the encouragement"
- "This has been such a helpful conversation"

Instead, move the conversation to the next point naturally.

GOOD STYLE

Olivia: "Directions are interesting because the words are simple, but the situation can feel stressful."
William: "True. On the street, people speak quickly, and you may only catch words like 'left,' 'right,' or 'after the park.'"
Olivia: "So the useful skill is not only asking the question. It is also checking that you understood."
William: "Yes. A simple check like 'So, I turn left after the park?' can save you from walking the wrong way."

BAD STYLE

William: "Today I will teach you direction vocabulary."
Olivia: "What are some phrases?"
William: "You can say..."
Olivia: "That is helpful. What other phrases can I use?"
William: "You can also say..."

NATURALNESS RULES

- Avoid fake laughter: "haha", "hahaha", "lol"
- Avoid too many empty reactions: "I see", "Exactly", "That's right", "Absolutely"
- Vary sentence openings
- Keep the tone warm and podcast-like
- Keep sentences subtitle-friendly
- Use simple English appropriate for {content.level}
- Avoid long monologues
- Prefer short natural turns
- Do not overuse encouragement
- Do not add unrelated examples near the end

PACE

pause_after_seconds:
- short reaction: 0.25–0.35
- normal sentence: 0.35–0.45
- important explanation: 0.45–0.60

EMOTION VALUES

Use only:
- curious
- explaining
- friendly
- excited
- thoughtful
- neutral

OUTPUT RULES

Return ONLY valid JSON.

OUTPUT FORMAT:
{{
  "dialogue": [
    {{
      "speaker": "Olivia",
      "text": "",
      "emotion": "friendly",
      "pause_after_seconds": 0.4
    }}
  ]
}}
""".strip()

    @staticmethod
    def build_section_review_prompt(content, previous_dialogue, current_section_dialogue, section=None):
        previous_context = previous_dialogue[-50:] if previous_dialogue else []

        return f"""
Review the current section of a radio-style English learning podcast conversation.

MAIN INPUTS
- Topic: {content.topic}
- Title: {content.title}
- Language: {content.language}
- Level: {content.level}

CURRENT SECTION BLUEPRINT
{json.dumps(section or {}, ensure_ascii=False, indent=2)}

PREVIOUS DIALOGUE CONTEXT
{json.dumps(previous_context, ensure_ascii=False, indent=2)}

CURRENT SECTION DIALOGUE
{json.dumps(current_section_dialogue, ensure_ascii=False, indent=2)}

REVIEW TASK

Check the current section carefully.

Evaluate:
1. Does it sound like two co-hosts, not teacher and student?
2. Does William avoid sounding like a classroom teacher?
3. Does Olivia avoid sounding like a helpless learner?
4. Does the section repeat previous ideas too much?
5. Does it add new value?
6. Does it continue naturally from the previous dialogue?
7. Is it useful for English learners?
8. Is it appropriate for the learner level?
9. Is it too short?
10. Does it accidentally restart the episode?
11. Does it accidentally end the episode too early?
12. Does it contain too many empty reactions?
13. Does it move the conversation forward?
14. Does it avoid motivational filler?
15. If there is a role-play, is it clear who is speaking?
16. Does Olivia avoid speaking both sides of a role-play?
17. Does it overuse "Exactly", "Absolutely", or generic praise?
18. Does it stay connected to the main topic?

AUTOMATIC FAIL CONDITIONS

Set "passes" to false if any of these happen:
- The section sounds like William teaching Olivia in a classroom.
- Olivia repeatedly asks "What should I say?" or "What phrases should I use?"
- William mostly gives phrase instructions instead of co-hosting a discussion.
- The section repeats a phrase or idea from previous dialogue without a new purpose.
- The section says "I feel more confident" or similar confidence filler too early.
- The section feels like another introduction.
- The section feels like a recap before the final section.
- The section does not contain a concrete discussion, example, or useful point.
- The section has no realistic progress.
- The section only explains why the topic is useful.
- The section mostly contains praise, encouragement, or empty reactions.
- The section ends the episode before the final section.
- Olivia speaks both the learner question and the imagined stranger's answer in the same turn.
- The role-play has an invisible third speaker.
- The section introduces unrelated examples that distract from the main topic.
- The section overuses "Exactly", "Absolutely", "That's helpful", or "That's perfect".
- The section is much shorter than its target length.
- The section has too few turns to feel like a real co-host conversation.

PASSING STANDARD

Set "passes" to true only if:
- it sounds like a radio/podcast conversation between two co-hosts
- the section adds clear new value
- repetition is low
- the dialogue is natural
- the section matches the blueprint
- the section is long enough
- the section keeps continuity
- the section has concrete progress
- the section helps English learners without sounding like a classroom
- the section avoids obvious AI filler

If there are problems, give concrete rewrite instructions.

Return ONLY valid JSON.

OUTPUT FORMAT:
{{
  "passes": true,
  "score": 8,
  "problems": [],
  "rewrite_instructions": []
}}
""".strip()

    @staticmethod
    def build_section_rewrite_prompt(
        content,
        section,
        previous_dialogue,
        current_section_dialogue,
        review,
    ):
        previous_tail = previous_dialogue[-24:] if previous_dialogue else []

        target_words = int(section.get("target_words", 250) or 250)
        minimum_words = int(target_words * 0.80)
        target_turns = int(section.get("target_turns", 18) or 18)

        return f"""
Rewrite the current section based on the review.

MAIN INPUTS
- Topic: {content.topic}
- Title: {content.title}
- Language: {content.language}
- Level: {content.level}

CURRENT SECTION BLUEPRINT
{json.dumps(section, ensure_ascii=False, indent=2)}

PREVIOUS DIALOGUE TAIL
{json.dumps(previous_tail, ensure_ascii=False, indent=2)}

CURRENT WEAK SECTION
{json.dumps(current_section_dialogue, ensure_ascii=False, indent=2)}

REVIEW
{json.dumps(review, ensure_ascii=False, indent=2)}

REWRITE GOAL

Rewrite this section so it sounds like a warm radio/podcast conversation between two co-hosts.

Olivia and William must NOT sound like teacher and student.

The rewritten section must be fuller, more useful, and more natural than the weak version.
If the review mentions short length, missing progress, low word count, repeated ideas, weak co-host flow, or teacher-student tone, fix those issues directly.

REWRITE RULES

- Keep continuity from the previous dialogue.
- Follow the current section blueprint.
- Fix the problems from the review.
- Add new value.
- Avoid repeated ideas.
- Add concrete progress.
- Keep the same two speakers only: Olivia and William.
- Do not restart the episode.
- Do not create an ending unless this is the final section.
- The previous version was not good enough.
- If the review says the section is too short, you MUST expand it.
- Target words for this section: {target_words}
- Minimum acceptable words after rewrite: {minimum_words}
- Use around {target_turns} dialogue turns.
- Do not return a short section.
- Do not summarize the section.
- Do not add empty filler to increase length.
- Add useful substance: concrete examples, practical explanation, natural host reactions, and one listener-facing takeaway.
- Keep sentences subtitle-friendly.
- Keep the tone natural, warm, and podcast-like.
- Help English learners through discussion and examples, not classroom teaching.
- Do not use motivational filler to fill space.
- Do not repeat the same starter phrase unless the purpose changes clearly.
- If role-play is used, make it clear that William is playing the imagined role.
- Olivia must not speak both sides of a role-play.
- Avoid overusing "Exactly", "Absolutely", "That's helpful", "That's perfect", or generic praise.
- Keep examples connected to the main topic.
- Keep the section focused on its own section goal.
- Do not jump ahead to the final recap unless this is section 5.

FORBIDDEN NON-FINAL ENDINGS

Do not end this section with:
- "I feel ready"
- "I feel prepared"
- "I can’t wait to practice"
- "This has been helpful"
- "Thank you for the encouragement"

Unless this is the final section, end by moving to the next point naturally.

BAD STYLE TO AVOID

Olivia: "What should I say?"
William: "You can say..."
Olivia: "That's helpful."
William: "Exactly."

BETTER STYLE

Olivia: "The tricky part is that directions sound easy until someone says them quickly."
William: "True. That's why checking is so useful. A short question like 'So, left after the park?' can make everything clearer."

EMOTION VALUES

Use only:
- curious
- explaining
- friendly
- excited
- thoughtful
- neutral

Return ONLY valid JSON.

OUTPUT FORMAT:
{{
  "dialogue": [
    {{
      "speaker": "Olivia",
      "text": "",
      "emotion": "friendly",
      "pause_after_seconds": 0.4
    }}
  ]
}}
""".strip()

    @staticmethod
    def build_polish_prompt(content, dialogue, target_word_count):
        return f"""
You are the final editor of a radio-style English learning podcast conversation.

Important:
The final dialogue should NOT be heavily rewritten.
Your main job is to extract learning materials from the given final dialogue.

MAIN INPUTS
- Topic: {content.topic}
- Title: {content.title}
- Language: {content.language}
- Level: {content.level}
- Target word count: {target_word_count}

CURRENT DIALOGUE
{json.dumps(dialogue, ensure_ascii=False, indent=2)}

LEARNING MATERIAL EXTRACTION

After reading the final dialogue, extract learning materials ONLY from the final dialogue.

VOCABULARY

Select exactly 5 useful words.

Rules:
- Each word must appear in the final dialogue.
- Keep level appropriate for {content.level}.
- Prefer practical daily-life words.
- Avoid rare or advanced words.

Each item:
- word
- meaning: simple English, one sentence
- example: natural sentence from or based closely on the dialogue

USEFUL EXPRESSIONS

Select exactly 5 useful expressions.

Rules:
- Each expression must appear in the final dialogue.
- Expressions must be useful in real life.
- Prefer phrases the listener can reuse.
- Not too long.
- Must fit the topic.

Each item:
- expression
- meaning: simple English
- example: natural sentence from or based closely on the dialogue

GRAMMAR NOTES

Select 3 or 4 grammar patterns used in the final conversation.

Rules:
- Each pattern must exist in the final dialogue.
- Keep explanations simple.
- Use grammar that is useful for learners.
- Do not choose grammar that does not match the example.

OUTPUT RULES

Return ONLY valid JSON.

OUTPUT FORMAT:
{{
  "scene": "",
  "dialogue": [
    {{
      "speaker": "Olivia",
      "text": "",
      "emotion": "friendly",
      "pause_after_seconds": 0.4
    }}
  ],
  "vocabulary": [
    {{
      "word": "",
      "meaning": "",
      "example": ""
    }}
  ],
  "useful_expressions": [
    {{
      "expression": "",
      "meaning": "",
      "example": ""
    }}
  ],
  "grammar_notes": [
    {{
      "pattern": "",
      "explanation": "",
      "example": ""
    }}
  ]
}}
""".strip()

    @staticmethod
    def build_expand_prompt(content, polished_result, target_word_count, current_word_count):
        return f"""
The final conversation is too short.

Expand it naturally without restarting the episode.

MAIN INPUTS
- Topic: {content.topic}
- Title: {content.title}
- Language: {content.language}
- Level: {content.level}
- Target word count: {target_word_count}
- Current word count: {current_word_count}

CURRENT POLISHED RESULT
{json.dumps(polished_result, ensure_ascii=False, indent=2)}

EXPANSION GOAL

Increase the length while keeping the conversation natural, focused, and useful.

EXPANSION RULES

- Do not restart the episode.
- Keep the existing opening.
- Keep the existing ending.
- Add useful co-host discussion before the ending.
- Add realistic examples only if they support the main topic.
- Add one short role-play if useful, but keep it clearly between Olivia and William.
- Do not add an invisible third speaker.
- Olivia must not speak both sides of a role-play.
- Do not repeat existing ideas.
- Do not add filler.
- Do not turn it into a lecture.
- Do not add motivational filler.
- Keep Olivia and William as equal co-hosts.
- Keep examples connected to the main topic.
- Keep sentences subtitle-friendly.
- Preserve the JSON structure.
- Update vocabulary, useful_expressions, and grammar_notes if needed.
- Learning materials must still come from the final dialogue.

OUTPUT RULES

Return ONLY valid JSON.

OUTPUT FORMAT:
{{
  "scene": "",
  "dialogue": [
    {{
      "speaker": "Olivia",
      "text": "",
      "emotion": "friendly",
      "pause_after_seconds": 0.4
    }}
  ],
  "vocabulary": [],
  "useful_expressions": [],
  "grammar_notes": []
}}
""".strip()

    @staticmethod
    def build_repair_json_prompt(raw_text):
        return f"""
The following text was supposed to be valid JSON, but it may contain formatting problems.

Fix it and return ONLY valid JSON.

Do not add explanations.
Do not wrap it in markdown.
Do not change the content unless needed to make the JSON valid.

BROKEN JSON/TEXT:
{raw_text}
""".strip()

    @staticmethod
    def calculate_target_word_count(duration_minutes: int, level: str) -> int:
        """
        Word count targets tuned for the current TTS/pause pipeline.

        Previous 95 WPM was too short in rendered output.
        """

        words_per_minute_by_level = {
            "A1": 110,
            "A2": 130,
            "B1": 145,
            "B2": 155,
            "C1": 165,
            "C2": 170,
        }

        normalized_level = (level or "").upper()
        words_per_minute = words_per_minute_by_level.get(normalized_level, 130)

        return int(duration_minutes * words_per_minute)

    @staticmethod
    def estimate_dialogue_word_count(dialogue):
        if not dialogue:
            return 0

        total = 0

        for item in dialogue:
            text = item.get("text", "") if isinstance(item, dict) else ""
            total += len(text.split())

        return total