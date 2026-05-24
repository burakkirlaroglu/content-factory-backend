# apps/content/services/episode_template_service.py

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from apps.content.models import Content
from apps.scripts.services.prompt_engine import PromptEngine


@dataclass(frozen=True)
class TopicProfile:
    key: str
    label: str
    main_situation: str
    core_example: str
    practical_focus: list[str]
    useful_phrases: list[str]
    common_confusions: list[str]
    roleplay_enabled: bool = True


class EpisodeTemplateService:
    """
    Builds deterministic episode plans.

    Why:
    - LLM is not reliable enough as the main episode planner.
    - LLM is better at writing dialogue inside controlled sections.
    - This service gives every topic a stable 5-section radio-show structure.
    """

    SECTION_COUNT = 5

    @classmethod
    def build_plan(cls, content: Content) -> dict[str, Any]:
        profile = cls._detect_topic_profile(content)
        target_word_count = cls._target_word_count(content)

        if profile.key == "directions_a2":
            return cls._build_directions_a2_plan(
                content=content,
                profile=profile,
                target_word_count=target_word_count,
            )

        return cls._build_generic_radio_plan(
            content=content,
            profile=profile,
            target_word_count=target_word_count,
        )

    @classmethod
    def _detect_topic_profile(cls, content: Content) -> TopicProfile:
        haystack = f"{content.title} {content.topic}".lower()
        level = (content.level or "").upper()

        if level == "A2" and cls._contains_any(
            haystack,
            [
                "direction",
                "directions",
                "asking for directions",
                "giving directions",
                "bus stop",
                "landmark",
                "landmarks",
                "left and right",
                "turn left",
                "turn right",
                "go straight",
                "yol tarifi",
                "tarif",
                "adres",
            ],
        ):
            return TopicProfile(
                key="directions_a2",
                label="asking for directions",
                main_situation=(
                    "a listener is in a new city and needs to find the bus stop "
                    "near the library"
                ),
                core_example=(
                    "Excuse me, how do I get to the bus stop near the library?"
                ),
                practical_focus=[
                    "asking politely",
                    "using landmarks",
                    "understanding simple route instructions",
                    "checking left and right",
                    "confirming the route",
                ],
                useful_phrases=[
                    "Excuse me, how do I get to the bus stop near the library?",
                    "Go straight for two blocks.",
                    "Turn right at the bakery.",
                    "The bus stop is across from the library.",
                    "Could you repeat that, please?",
                    "Did you say right at the bakery?",
                    "I just want to check.",
                ],
                common_confusions=[
                    "missing one detail",
                    "mixing up left and right",
                    "not recognizing a landmark",
                    "pretending to understand instead of checking",
                ],
                roleplay_enabled=True,
            )

        if cls._contains_any(
            haystack,
            [
                "in on at",
                "in, on, at",
                "preposition",
                "prepositions",
                "time and place",
                "grammar",
            ],
        ):
            return TopicProfile(
                key="grammar_prepositions",
                label="using in, on, and at",
                main_situation=(
                    "the hosts compare small daily sentences about time and place"
                ),
                core_example=(
                    "at 8 PM, on Monday, in the morning, at home, on the table, in the city"
                ),
                practical_focus=[
                    "using prepositions naturally",
                    "hearing the difference in daily sentences",
                    "avoiding common learner mistakes",
                    "creating simple example sentences",
                ],
                useful_phrases=[
                    "at 8 PM",
                    "on Monday",
                    "in the morning",
                    "at home",
                    "on the table",
                    "in the city",
                    "I will be there in two hours.",
                    "I worked for three hours.",
                ],
                common_confusions=[
                    "using in with exact times",
                    "using at with days",
                    "confusing in two hours and for two hours",
                    "translating directly from another language",
                ],
                roleplay_enabled=False,
            )

        if cls._contains_any(
            haystack,
            [
                "restaurant",
                "ordering food",
                "food order",
                "menu",
                "waiter",
                "meal",
                "cafe",
                "café",
            ],
        ):
            return TopicProfile(
                key="restaurant",
                label="ordering food in English",
                main_situation=(
                    "a listener is at a small restaurant and wants to order food politely"
                ),
                core_example=(
                    "Could I have a chicken sandwich and a bottle of water, please?"
                ),
                practical_focus=[
                    "ordering politely",
                    "asking about the menu",
                    "checking price or ingredients",
                    "handling a small problem",
                ],
                useful_phrases=[
                    "Could I have ... please?",
                    "What do you recommend?",
                    "Does this come with ...?",
                    "Could I get the bill, please?",
                    "Can I have it without onions?",
                ],
                common_confusions=[
                    "sounding too direct",
                    "not understanding menu questions",
                    "forgetting please",
                    "not knowing how to ask for the bill",
                ],
                roleplay_enabled=True,
            )

        if cls._contains_any(
            haystack,
            [
                "hotel",
                "check in",
                "check-in",
                "reservation",
                "reception",
                "room",
            ],
        ):
            return TopicProfile(
                key="hotel",
                label="checking in at a hotel",
                main_situation=(
                    "a listener arrives at a hotel and needs to check in at reception"
                ),
                core_example="Hi, I have a reservation under the name Olivia.",
                practical_focus=[
                    "checking in",
                    "asking about breakfast",
                    "asking about Wi-Fi",
                    "confirming room details",
                    "asking for help politely",
                ],
                useful_phrases=[
                    "I have a reservation under the name ...",
                    "Is breakfast included?",
                    "What time is check-out?",
                    "Could I have the Wi-Fi password?",
                    "Could you help me with my room key?",
                ],
                common_confusions=[
                    "not knowing what under the name means",
                    "confusing check-in and check-out",
                    "asking too indirectly",
                    "missing hotel staff questions",
                ],
                roleplay_enabled=True,
            )

        return cls._generic_topic_profile(content)

    @classmethod
    def _generic_topic_profile(cls, content: Content) -> TopicProfile:
        topic = cls._clean_topic_label(content.topic or content.title)

        return TopicProfile(
            key="generic",
            label=topic,
            main_situation=(
                f"the hosts discuss practical English for {topic} using one clear everyday situation"
            ),
            core_example=f"a simple real-life example about {topic}",
            practical_focus=[
                f"understanding {topic} in real life",
                "using simple natural phrases",
                "noticing common learner confusion",
                "practicing one small example out loud",
            ],
            useful_phrases=[
                f"a simple question about {topic}",
                f"a natural answer about {topic}",
                "Could you say that again, please?",
                "I just want to check.",
                "Let me try that sentence.",
            ],
            common_confusions=[
                "trying to translate directly",
                "using phrases without context",
                "not checking when something is unclear",
            ],
            roleplay_enabled=True,
        )

    @classmethod
    def _build_directions_a2_plan(
        cls,
        content: Content,
        profile: TopicProfile,
        target_word_count: int,
    ) -> dict[str, Any]:
        section_targets = cls._distribute_words(
            total=target_word_count,
            ratios=[0.16, 0.20, 0.24, 0.25, 0.15],
        )

        return {
            "scene": (
                "Olivia and William host a warm English learning radio show. "
                "They use one clear example: a listener is in a new city and needs "
                "to find the bus stop near the library. The episode focuses on "
                "asking politely, understanding directions, checking landmarks, "
                "and confirming the route."
            ),
            "episode_goal": (
                "Help A2 English learners ask for directions politely, understand "
                "simple route instructions, use landmarks, and confirm directions."
            ),
            "target_word_count": target_word_count,
            "plan_source": "static_template",
            "template_name": "directions_a2_radio_hosts_v3",
            "topic_profile": profile.__dict__,
            "sections": [
                {
                    "index": 1,
                    "name": "Opening and topic hook",
                    "goal": (
                        "Open the radio show and introduce asking for directions as "
                        "a real-life English skill."
                    ),
                    "conversation_progression": (
                        "The hosts introduce the topic and agree to use one main "
                        "example throughout the episode: finding the bus stop near "
                        "the library in a new city."
                    ),
                    "concrete_progress": (
                        "Establish the main situation: someone is in a new city and "
                        "needs the bus stop near the library."
                    ),
                    "new_information": [
                        "Asking for directions is not only about phrases.",
                        "The listener also needs to listen for turns, landmarks, and distance.",
                        "The episode follows one clear example instead of many disconnected places.",
                    ],
                    "must_include_naturally": [
                        "asking for directions",
                        "new city",
                        "bus stop near the library",
                        "polite and clear",
                    ],
                    "avoid_repeating": [
                        "Do not start listing many phrases.",
                        "Do not start a role-play yet.",
                        "Do not overuse Exactly, Absolutely, Great, Perfect, For sure, or Sounds great.",
                        "Do not use confidence filler.",
                    ],
                    "transition_from_previous": "",
                    "target_words": section_targets[0],
                    "target_turns": 10,
                    "rules": [
                        "Olivia and William are equal co-hosts.",
                        "No teacher-student rhythm.",
                        "No role-play in this section.",
                        "Set one main journey for the whole episode.",
                    ],
                },
                {
                    "index": 2,
                    "name": "Polite ways to ask",
                    "goal": (
                        "Discuss how to ask for directions politely without turning "
                        "the episode into a phrase list."
                    ),
                    "conversation_progression": (
                        "The hosts choose one main question and explain why it works. "
                        "They keep the focus on the bus stop near the library."
                    ),
                    "concrete_progress": (
                        "Introduce the main question: 'Excuse me, how do I get to the "
                        "bus stop near the library?'"
                    ),
                    "new_information": [
                        "Start with Excuse me.",
                        "Ask one clear question.",
                        "Add the destination and a landmark when possible.",
                    ],
                    "must_include_naturally": [
                        "Excuse me",
                        "How do I get to the bus stop near the library?",
                        "near the library",
                        "polite question",
                    ],
                    "avoid_repeating": [
                        "Do not repeat the full opening.",
                        "Do not say What phrases should I use?",
                        "Do not introduce museum, café, market, or hotel as new destinations.",
                    ],
                    "transition_from_previous": (
                        "Move from why directions matter into the first clear question."
                    ),
                    "target_words": section_targets[1],
                    "target_turns": 12,
                    "rules": [
                        "This is discussion, not classroom teaching.",
                        "Keep one main destination: the bus stop near the library.",
                        "William may explain, but Olivia should also make observations.",
                        "Avoid using recap language in this section.",
                    ],
                },
                {
                    "index": 3,
                    "name": "Clean role-play with fixed roles",
                    "goal": (
                        "Demonstrate one clean role-play where Olivia asks for directions "
                        "and William clearly plays the local person."
                    ),
                    "conversation_progression": (
                        "The hosts frame the role-play, perform it, and briefly comment "
                        "on why the confirmation is useful."
                    ),
                    "concrete_progress": (
                        "Olivia asks: 'Excuse me, how do I get to the bus stop near the library?' "
                        "William answers as the local person: 'Go straight for two blocks, then "
                        "turn right at the bakery. The bus stop is across from the library.' "
                        "Olivia confirms the route."
                    ),
                    "new_information": [
                        "Go straight for two blocks.",
                        "Turn right at the bakery.",
                        "Across from the library.",
                        "Confirm the route before walking away.",
                    ],
                    "must_include_naturally": [
                        "I'll play the local person",
                        "Go straight for two blocks",
                        "turn right at the bakery",
                        "across from the library",
                        "So, I go straight for two blocks, then right at the bakery?",
                    ],
                    "avoid_repeating": [
                        "Do not switch roles.",
                        "Do not let William ask the learner question.",
                        "Do not let Olivia answer her own question.",
                        "Do not begin the role-play with the answer.",
                        "Do not use feel more confident.",
                    ],
                    "transition_from_previous": (
                        "Move from discussing the question into a clear demonstration."
                    ),
                    "target_words": section_targets[2],
                    "target_turns": 16,
                    "rules": [
                        "ROLE_LOCK: Olivia asks the learner-side question.",
                        "ROLE_LOCK: William answers as the local person.",
                        "ROLE_LOCK: Roles must not switch in this section.",
                        "The role-play must start with Olivia asking the question.",
                        "William must not say the learner question.",
                        "Olivia must not answer as the local person.",
                        "After the role-play, both hosts briefly discuss why confirming helps.",
                    ],
                },
                {
                    "index": 4,
                    "name": "Clarifying confusion",
                    "goal": (
                        "Show how to clarify directions when one important detail is missed."
                    ),
                    "conversation_progression": (
                        "The hosts continue the same route. Olivia notices that a listener "
                        "might miss the phrase 'right at the bakery'. William and Olivia "
                        "show how to clarify that one detail without starting a new role-play."
                    ),
                    "concrete_progress": (
                        "Required mini-scene: Olivia says she missed one detail. William says "
                        "checking one detail is normal. Olivia asks: 'Did you say right at the bakery?' "
                        "William answers: 'Yes, right at the bakery, then the bus stop is across from the library.' "
                        "Olivia asks: 'So the bus stop is across from the library?' William confirms. "
                        "Both hosts briefly explain why repeating back helps."
                    ),
                    "new_information": [
                        "Ask someone to repeat one detail politely.",
                        "Check one detail instead of pretending to understand.",
                        "Repeat the route back in a short sentence.",
                    ],
                    "must_include_naturally": [
                        "Could you repeat that, please?",
                        "Did you say right at the bakery?",
                        "Yes, right at the bakery",
                        "So the bus stop is across from the library?",
                        "I just want to check.",
                    ],
                    "avoid_repeating": [
                        "Do not redo the full role-play from section 3.",
                        "Do not start another role-play.",
                        "Do not say How about we try a quick role-play?",
                        "Do not introduce a new destination.",
                        "Do not use confidence filler.",
                        "Do not make William lecture Olivia.",
                    ],
                    "transition_from_previous": (
                        "Move from the clean route into what happens when one detail is missed."
                    ),
                    "target_words": section_targets[3],
                    "target_turns": 14,
                    "rules": [
                        "Keep the same route: bus stop, library, bakery.",
                        "Focus only on clarification and confirmation.",
                        "Do not start a second full role-play.",
                        "No teacher-student tone.",
                        "Use a mini-scene, not a phrase explanation list.",
                        "Both hosts must contribute naturally.",
                    ],
                },
                {
                    "index": 5,
                    "name": "Recap and listener practice",
                    "goal": (
                        "Recap the useful language and give listeners a simple practice challenge."
                    ),
                    "conversation_progression": (
                        "The hosts summarize the main steps: start politely, ask clearly, "
                        "listen for landmarks, and confirm the route."
                    ),
                    "concrete_progress": (
                        "Give the listener one practice task: say the full question and then "
                        "confirm the route using the bakery/library example."
                    ),
                    "new_information": [
                        "A simple listener practice challenge.",
                        "Short recap of the main route.",
                        "Warm outro.",
                    ],
                    "must_include_naturally": [
                        "Excuse me, how do I get to the bus stop near the library?",
                        "Go straight for two blocks",
                        "turn right at the bakery",
                        "across from the library",
                        "Try saying it out loud",
                    ],
                    "avoid_repeating": [
                        "Do not introduce new locations.",
                        "Do not add another role-play.",
                        "Do not use You’ll do great or Practice makes perfect.",
                    ],
                    "transition_from_previous": (
                        "Move from clarification into a short recap and practice challenge."
                    ),
                    "target_words": section_targets[4],
                    "target_turns": 10,
                    "rules": [
                        "This is the final section.",
                        "Keep the outro warm but not motivationally excessive.",
                        "One soft channel support message is allowed if natural.",
                        "Do not add new examples.",
                        "The final two turns must clearly close the episode.",
                    ],
                },
            ],
        }

    @classmethod
    def _build_generic_radio_plan(
        cls,
        content: Content,
        profile: TopicProfile,
        target_word_count: int,
    ) -> dict[str, Any]:
        section_targets = cls._distribute_words(
            total=target_word_count,
            ratios=[0.18, 0.22, 0.24, 0.21, 0.15],
        )

        topic_label = profile.label
        roleplay_instruction = (
            "Use one short role-play or imagined example if it helps the topic."
            if profile.roleplay_enabled
            else "Do not use a role-play. Use natural examples instead."
        )

        return {
            "scene": (
                f"Olivia and William host a warm English learning radio show. "
                f"They discuss {topic_label} for English learners using one clear "
                f"practical situation: {profile.main_situation}."
            ),
            "episode_goal": (
                f"Help {content.level} English learners understand {topic_label}, "
                f"use practical phrases, avoid common confusion, and practice one "
                f"small real-life example."
            ),
            "target_word_count": target_word_count,
            "plan_source": "generic_static_template",
            "template_name": "generic_radio_hosts_v1",
            "topic_profile": profile.__dict__,
            "sections": [
                {
                    "index": 1,
                    "name": "Opening and topic hook",
                    "goal": (
                        f"Open the radio show and introduce {topic_label} as a useful "
                        f"real-life English topic."
                    ),
                    "conversation_progression": (
                        f"The hosts introduce {topic_label} and set one practical "
                        f"situation for the episode: {profile.main_situation}."
                    ),
                    "concrete_progress": (
                        f"Establish why {topic_label} matters and what situation the "
                        f"hosts will use."
                    ),
                    "new_information": [
                        f"{topic_label} is useful in real communication.",
                        "The episode will follow one clear practical situation.",
                        "The hosts will discuss examples naturally, not as a classroom lesson.",
                    ],
                    "must_include_naturally": [
                        topic_label,
                        profile.main_situation,
                        "real life",
                        "clear and natural English",
                    ],
                    "avoid_repeating": [
                        "Do not start listing many phrases.",
                        "Do not start a role-play yet.",
                        "Do not overuse Exactly, Absolutely, Great, or Perfect.",
                        "Do not use confidence filler.",
                    ],
                    "transition_from_previous": "",
                    "target_words": section_targets[0],
                    "target_turns": 10,
                    "rules": [
                        "Olivia and William are equal co-hosts.",
                        "No teacher-student rhythm.",
                        "No role-play in this section.",
                        "Set one main thread for the whole episode.",
                    ],
                },
                {
                    "index": 2,
                    "name": "Core idea and useful language",
                    "goal": (
                        f"Discuss the core idea of {topic_label} and introduce the "
                        f"most useful language naturally."
                    ),
                    "conversation_progression": (
                        "The hosts explain the main idea through discussion and one "
                        "simple example."
                    ),
                    "concrete_progress": f"Introduce the core example: {profile.core_example}.",
                    "new_information": profile.practical_focus[:3],
                    "must_include_naturally": profile.useful_phrases[:3],
                    "avoid_repeating": [
                        "Do not repeat the opening.",
                        "Do not say What phrases should I use?",
                        "Do not turn this into a phrase list.",
                    ],
                    "transition_from_previous": (
                        "Move from why the topic matters into the first useful example."
                    ),
                    "target_words": section_targets[1],
                    "target_turns": 12,
                    "rules": [
                        "This is discussion, not classroom teaching.",
                        "William may explain, but Olivia should also make observations.",
                        "Use one clear example instead of many disconnected examples.",
                    ],
                },
                {
                    "index": 3,
                    "name": "Guided example",
                    "goal": f"Demonstrate {topic_label} through one guided example.",
                    "conversation_progression": (
                        "The hosts walk through one practical example and explain how "
                        "it would sound in real life."
                    ),
                    "concrete_progress": (
                        f"Use this example as the main demonstration: {profile.core_example}."
                    ),
                    "new_information": profile.practical_focus,
                    "must_include_naturally": profile.useful_phrases[:5],
                    "avoid_repeating": [
                        "Do not switch roles unclearly.",
                        "Do not let one speaker speak both sides of a role-play.",
                        "Do not use feel more confident.",
                    ],
                    "transition_from_previous": (
                        "Move from useful language into a concrete demonstration."
                    ),
                    "target_words": section_targets[2],
                    "target_turns": 14,
                    "rules": [
                        roleplay_instruction,
                        "If role-play is used, state the roles clearly before it starts.",
                        "Roles must not switch during the example.",
                        "After the example, both hosts briefly discuss why it works.",
                    ],
                },
                {
                    "index": 4,
                    "name": "Common confusion and clarification",
                    "goal": (
                        f"Discuss common confusion around {topic_label} and show how "
                        f"to clarify naturally."
                    ),
                    "conversation_progression": (
                        "The hosts discuss one or two common learner mistakes and show "
                        "how to repair confusion politely."
                    ),
                    "concrete_progress": (
                        "Use the same main situation and show how a listener can check "
                        "or clarify one unclear detail."
                    ),
                    "new_information": profile.common_confusions,
                    "must_include_naturally": [
                        "Could you say that again, please?",
                        "I just want to check.",
                        "Let me try that again.",
                    ],
                    "avoid_repeating": [
                        "Do not introduce a new unrelated situation.",
                        "Do not start a second full role-play.",
                        "Do not use confidence filler.",
                    ],
                    "transition_from_previous": (
                        "Move from the guided example into what can go wrong and how to fix it."
                    ),
                    "target_words": section_targets[3],
                    "target_turns": 12,
                    "rules": [
                        "Keep the same main situation.",
                        "Focus on clarification and correction.",
                        "No teacher-student tone.",
                    ],
                },
                {
                    "index": 5,
                    "name": "Recap and listener practice",
                    "goal": (
                        f"Recap the useful ideas about {topic_label} and give listeners "
                        f"one simple practice task."
                    ),
                    "conversation_progression": (
                        "The hosts summarize the most useful points and invite listeners "
                        "to practice one sentence out loud."
                    ),
                    "concrete_progress": (
                        f"Give the listener a short practice challenge based on: {profile.core_example}."
                    ),
                    "new_information": [
                        "A simple listener practice challenge.",
                        "Short recap of the main example.",
                        "Warm outro.",
                    ],
                    "must_include_naturally": profile.useful_phrases[:3] + [
                        "Try saying it out loud"
                    ],
                    "avoid_repeating": [
                        "Do not introduce new examples.",
                        "Do not add another role-play.",
                        "Do not use You’ll do great or Practice makes perfect.",
                    ],
                    "transition_from_previous": (
                        "Move from clarification into a short recap and practice challenge."
                    ),
                    "target_words": section_targets[4],
                    "target_turns": 10,
                    "rules": [
                        "This is the final section.",
                        "Keep the outro warm but not motivationally excessive.",
                        "One soft channel support message is allowed if natural.",
                        "Do not add new examples.",
                    ],
                },
            ],
        }

    @staticmethod
    def _contains_any(text: str, keywords: list[str]) -> bool:
        return any(keyword in text for keyword in keywords)

    @staticmethod
    def _clean_topic_label(value: str) -> str:
        cleaned = " ".join((value or "this topic").strip().split())

        if len(cleaned) > 120:
            cleaned = cleaned[:117].rstrip() + "..."

        return cleaned

    @staticmethod
    def _target_word_count(content: Content) -> int:
        if getattr(content, "target_word_count", None):
            return int(content.target_word_count)

        return PromptEngine.calculate_target_word_count(
            duration_minutes=int(content.duration_minutes),
            level=content.level,
        )

    @staticmethod
    def _distribute_words(total: int, ratios: list[float]) -> list[int]:
        if total <= 0:
            total = 900

        raw_values = [int(total * ratio) for ratio in ratios]
        difference = total - sum(raw_values)

        if raw_values:
            raw_values[-1] += difference

        return raw_values