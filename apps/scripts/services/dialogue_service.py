# apps/content/services/dialogue_service.py

from __future__ import annotations

from typing import Any

from django.db import transaction

from apps.content.models import (
    Content,
)
from apps.notifications.services.content_pipeline_notification_service import ContentPipelineNotificationService
from apps.pipelines.models import ContentPipelineEvent
from apps.scripts.models import ContentSection, ContentEpisodePlan, ContentScript
from apps.scripts.services.episode_template_service import EpisodeTemplateService
from apps.content.services.llm_service import LLMService
from apps.scripts.services.prompt_engine import PromptEngine
from apps.learning.services.learning_data_service import LearningDataService
from apps.scripts.services.script_data_service import ScriptDataService


class DialogueService:
    """
    DB-based dialogue generation pipeline.

    Current mode:
    - Template-first episode planning.
    - Section-level generation.
    - Section-level review/rewrite.
    - Non-strict quality gate by default.
    - Final dialogue comes from section merge, not final polish rewrite.
    """

    FINAL_SECTION_INDEX = 5

    ALLOWED_SPEAKERS = {"Olivia", "William"}

    ALLOWED_EMOTIONS = {
        "curious",
        "explaining",
        "friendly",
        "excited",
        "thoughtful",
        "neutral",
    }

    MINIMUM_WORD_RATIO = 0.85
    MAX_REWRITE_ATTEMPTS = 2
    MAX_EXPAND_ATTEMPTS = 1

    STRICT_QUALITY_GATE = False

    USE_FINAL_POLISH_FOR_DIALOGUE = False
    EXTRACT_LEARNING_MATERIALS_WITH_LLM = True

    MIN_SECTION_TURN_COUNT = 6
    MAX_SAME_SPEAKER_RUN = 2

    MIN_SECTION_WORD_RATIO = 0.70
    TARGET_SECTION_WORD_RATIO_AFTER_REWRITE = 0.80

    REPEATED_PHRASE_LIMITS = {
        "exactly": 0,
        "absolutely": 0,
        "definitely": 0,
        "for sure": 0,
        "sounds great": 0,
        "good idea": 0,
        "perfect": 0,
        "great": 1,

        "that's right": 1,
        "that’s right": 1,
        "right!": 1,

        "that's helpful": 0,
        "that’s helpful": 0,
        "this is helpful": 0,
        "this is really helpful": 0,
        "that's a great point": 0,
        "that’s a great point": 0,
        "that's a great tip": 0,
        "that’s a great tip": 0,
        "that's perfect": 0,
        "that’s perfect": 0,
        "that sounds easy": 0,

        "i can't wait": 0,
        "i can’t wait": 0,
        "feel more confident": 0,
        "build confidence": 0,
        "i feel more confident": 0,
        "i feel much more confident": 0,
        "i feel ready": 0,
        "i feel prepared": 0,
        "you'll do great": 0,
        "you will do great": 0,
        "practice makes perfect": 0,

        "excuse me, can you help me": 2,
        "where is the nearest bus stop": 1,
        "can you repeat that, please": 2,
        "could you say that again": 2,
        "could you repeat that": 2,
        "sorry, could you repeat that": 2,

        "what should i say": 1,
        "what are some good phrases": 1,
        "what phrases should i know": 1,
        "what phrases should i use": 1,
        "what other phrases": 1,
        "what are some of the phrases": 1,
    }

    PREMATURE_ENDING_PATTERNS = {
        "i feel ready",
        "i feel prepared",
        "i can't wait to practice",
        "thank you for the encouragement",
        "this has been such a helpful conversation",
        "i feel ready to explore",
        "i can ask for directions now",
        "i feel more confident",
        "i feel much more confident",
    }

    WEAK_FILLER_PATTERNS = {
        "that's great to hear",
        "that’s great to hear",
        "that's the spirit",
        "that’s the spirit",
        "you'll do great",
        "you will do great",
        "practice makes perfect",
        "keep practicing",
        "you've got this",
        "you’ve got this",
        "you are doing great",
        "you're doing great",
        "you’re doing great",
        "you're doing really well",
        "you’re doing really well",
        "the more you practice, the easier it gets",
        "it's all about feeling comfortable",
        "it’s all about feeling comfortable",
    }

    OUTRO_PATTERNS = {
        "thanks for listening",
        "thank you for listening",
        "thanks for joining us",
        "thank you for joining us",
        "see you next time",
        "until next time",
        "take care",
        "bye",
    }

    @classmethod
    def generate(cls, content: Content) -> dict[str, Any]:
        llm = LLMService()

        try:
            cls._prepare_content_for_generation(content)

            plan_data = cls._generate_and_store_plan(
                llm=llm,
                content=content,
            )

            sections = cls._create_sections_from_plan(
                content=content,
                plan_data=plan_data,
            )

            cls._generate_all_sections(
                llm=llm,
                content=content,
                plan_data=plan_data,
                sections=sections,
            )

            final_result = cls._polish_and_store_final_dialogue(
                llm=llm,
                content=content,
            )

            cls._add_event(
                content=content,
                status="dialogue_generated",
                message="Final dialogue generated successfully.",
                metadata={
                    "dialogue_turns": len(final_result.get("dialogue", [])),
                    "word_count": cls._estimate_dialogue_word_count(
                        final_result.get("dialogue", [])
                    ),
                },
            )

            return final_result

        except Exception as exc:
            cls._mark_content_failed(content, exc)
            raise

    @classmethod
    def _prepare_content_for_generation(cls, content: Content) -> None:
        target_word_count = cls._target_word_count(content)

        content.status = "planning"
        content.error_message = None
        content.target_word_count = target_word_count

        content.save(
            update_fields=[
                "status",
                "error_message",
                "target_word_count",
                "updated_at",
            ]
        )

        ScriptDataService.clear_for_content(content)
        LearningDataService.clear_for_content(content)

        ContentSection.objects.filter(content=content).delete()
        ContentEpisodePlan.objects.filter(content=content).delete()

        cls._add_event(
            content=content,
            status="planning",
            message="Dialogue generation started. Old plan, sections, script and learning data were cleared.",
            metadata={
                "target_word_count": target_word_count,
                "duration_minutes": content.duration_minutes,
                "level": content.level,
            },
        )

    @classmethod
    def _generate_and_store_plan(
            cls,
            llm: LLMService,
            content: Content,
    ) -> dict[str, Any]:
        try:
            plan_data = EpisodeTemplateService.build_plan(content)
            plan_source = plan_data.get("plan_source", "template")
        except Exception as exc:
            cls._add_event(
                content=content,
                status="template_plan_failed",
                message=str(exc),
                metadata={"fallback": "llm_plan"},
            )
            plan_data = llm.generate_conversation_plan(content)
            plan_source = "llm_fallback"

        if not isinstance(plan_data, dict):
            raise ValueError("Conversation plan must be a JSON object.")

        sections = plan_data.get("sections", [])

        if not isinstance(sections, list) or not sections:
            raise ValueError("Conversation plan must include non-empty sections.")

        episode_plan = ContentEpisodePlan.objects.create(
            content=content,
            scene=plan_data.get("scene") or "",
            episode_goal=plan_data.get("episode_goal") or "",
            target_word_count=int(
                plan_data.get("target_word_count")
                or cls._target_word_count(content)
            ),
            target_section_count=len(sections),
            raw_plan=plan_data,
            status="generated",
        )

        content.status = "plan_generated"
        content.save(update_fields=["status", "updated_at"])

        cls._add_event(
            content=content,
            status="plan_generated",
            message=f"Episode plan generated and stored. Source: {plan_source}.",
            metadata={
                "episode_plan_id": episode_plan.id,
                "section_count": len(sections),
                "plan_source": plan_source,
                "template_name": plan_data.get("template_name"),
            },
        )

        return plan_data

    @classmethod
    def _create_sections_from_plan(
            cls,
            content: Content,
            plan_data: dict[str, Any],
    ) -> list[ContentSection]:
        episode_plan = content.episode_plan
        raw_sections = plan_data.get("sections", [])

        created_sections = []

        with transaction.atomic():
            for fallback_index, raw_section in enumerate(raw_sections, start=1):
                if not isinstance(raw_section, dict):
                    continue

                index = cls._safe_int(raw_section.get("index"), fallback_index)

                section = ContentSection.objects.create(
                    content=content,
                    plan=episode_plan,
                    index=index,
                    name=raw_section.get("name") or f"Section {index}",
                    goal=raw_section.get("goal") or "",
                    conversation_progression=raw_section.get(
                        "conversation_progression"
                    )
                    or "",
                    concrete_progress=raw_section.get("concrete_progress") or "",
                    transition_from_previous=raw_section.get(
                        "transition_from_previous"
                    )
                    or "",
                    target_words=cls._safe_int(
                        raw_section.get("target_words"),
                        0,
                    ),
                    target_turns=cls._safe_int(
                        raw_section.get("target_turns"),
                        0,
                    ),
                    new_information=cls._ensure_list(
                        raw_section.get("new_information")
                    ),
                    must_include_naturally=cls._ensure_list(
                        raw_section.get("must_include_naturally")
                    ),
                    avoid_repeating=cls._ensure_list(
                        raw_section.get("avoid_repeating")
                    ),
                    rules=cls._ensure_list(raw_section.get("rules")),
                    dialogue=[],
                    review={},
                    word_count=0,
                    turn_count=0,
                    review_score=0,
                    review_passes=False,
                    generation_attempts=0,
                    rewrite_attempts=0,
                    status="pending",
                )

                created_sections.append(section)

        content.status = "sections_generating"
        content.save(update_fields=["status", "updated_at"])

        cls._add_event(
            content=content,
            status="sections_created",
            message="Content sections were created from the episode plan.",
            metadata={"section_count": len(created_sections)},
        )

        return list(
            ContentSection.objects.filter(content=content).order_by("index")
        )

    @classmethod
    def _generate_all_sections(
            cls,
            llm: LLMService,
            content: Content,
            plan_data: dict[str, Any],
            sections: list[ContentSection],
    ) -> None:
        dialogue_so_far = []

        for section in sections:
            section_dialogue = cls._generate_single_section(
                llm=llm,
                content=content,
                plan_data=plan_data,
                section=section,
                previous_dialogue=dialogue_so_far,
            )

            dialogue_so_far.extend(section_dialogue)

        content.status = "sections_generated"
        content.save(update_fields=["status", "updated_at"])

        cls._add_event(
            content=content,
            status="sections_generated",
            message="All sections generated.",
            metadata={
                "total_turns": len(dialogue_so_far),
                "total_word_count": cls._estimate_dialogue_word_count(
                    dialogue_so_far
                ),
            },
        )

    @classmethod
    def _generate_single_section(
            cls,
            llm: LLMService,
            content: Content,
            plan_data: dict[str, Any],
            section: ContentSection,
            previous_dialogue: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        section.status = "generating"
        section.generation_attempts += 1
        section.error_message = None
        section.review = {}
        section.review_score = 0
        section.review_passes = False
        section.save(
            update_fields=[
                "status",
                "generation_attempts",
                "error_message",
                "review",
                "review_score",
                "review_passes",
                "updated_at",
            ]
        )

        cls._add_event(
            content=content,
            section=section,
            status="section_generating",
            message=f"Generating section {section.index}.",
        )

        try:
            result = llm.generate_dialogue_section(
                content=content,
                plan=plan_data,
                section=cls._section_to_prompt_dict(section),
                previous_dialogue=previous_dialogue,
            )

            section_dialogue = cls._normalize_dialogue(
                result.get("dialogue", [])
            )

            section_dialogue = cls._cleanup_section_dialogue(
                existing_dialogue=previous_dialogue,
                new_dialogue=section_dialogue,
                section=section,
            )

            section.dialogue = section_dialogue
            section.word_count = cls._estimate_dialogue_word_count(section_dialogue)
            section.turn_count = len(section_dialogue)
            section.status = "generated"
            section.save(
                update_fields=[
                    "dialogue",
                    "word_count",
                    "turn_count",
                    "status",
                    "updated_at",
                ]
            )

            cls._add_event(
                content=content,
                section=section,
                status="section_generated",
                message=f"Section {section.index} generated.",
                metadata={
                    "word_count": section.word_count,
                    "turn_count": section.turn_count,
                },
            )

            review = cls._get_section_review(
                llm=llm,
                content=content,
                section=section,
                previous_dialogue=previous_dialogue,
                section_dialogue=section_dialogue,
            )

            if cls._section_needs_rewrite(review):
                rewritten_dialogue = cls._rewrite_section(
                    llm=llm,
                    content=content,
                    section=section,
                    previous_dialogue=previous_dialogue,
                    current_section_dialogue=section_dialogue,
                    review=review,
                )

                if rewritten_dialogue:
                    section_dialogue = rewritten_dialogue

                    review = cls._get_section_review(
                        llm=llm,
                        content=content,
                        section=section,
                        previous_dialogue=previous_dialogue,
                        section_dialogue=section_dialogue,
                    )

            review_passes = not cls._section_needs_rewrite(review)

            if not review_passes and cls.STRICT_QUALITY_GATE:
                cls._fail_section(
                    content=content,
                    section=section,
                    message=f"Section {section.index} failed quality gate.",
                    review=review,
                )
                raise ValueError(f"Section {section.index} failed quality gate.")

            section.dialogue = section_dialogue
            section.word_count = cls._estimate_dialogue_word_count(section_dialogue)
            section.turn_count = len(section_dialogue)
            section.review = review or {}
            section.review_score = cls._safe_int((review or {}).get("score"), 0)
            section.review_passes = review_passes
            section.status = "ready" if review_passes else "ready_with_warnings"
            section.error_message = None if review_passes else "Section has quality warnings."
            section.save(
                update_fields=[
                    "dialogue",
                    "word_count",
                    "turn_count",
                    "review",
                    "review_score",
                    "review_passes",
                    "status",
                    "error_message",
                    "updated_at",
                ]
            )

            cls._add_event(
                content=content,
                section=section,
                status=section.status,
                message=f"Section {section.index} completed.",
                metadata={
                    "word_count": section.word_count,
                    "turn_count": section.turn_count,
                    "review_score": section.review_score,
                    "review_passes": section.review_passes,
                    "problems": (review or {}).get("problems", []),
                },
            )

            return section_dialogue

        except Exception as exc:
            section.status = "failed"
            section.error_message = str(exc)
            section.save(update_fields=["status", "error_message", "updated_at"])

            cls._add_event(
                content=content,
                section=section,
                status="section_failed",
                message=str(exc),
            )

            raise

    @classmethod
    def _get_section_review(
            cls,
            llm: LLMService,
            content: Content,
            section: ContentSection,
            previous_dialogue: list[dict[str, Any]],
            section_dialogue: list[dict[str, Any]],
    ) -> dict[str, Any]:
        deterministic_review = cls._validate_section_dialogue(
            section=section,
            section_dialogue=section_dialogue,
            previous_dialogue=previous_dialogue,
        )

        if deterministic_review is not None:
            cls._store_review(
                content=content,
                section=section,
                review=deterministic_review,
                status="review_failed",
                message=f"Section {section.index} failed deterministic validation.",
            )
            return deterministic_review

        return cls._review_section(
            llm=llm,
            content=content,
            section=section,
            previous_dialogue=previous_dialogue,
            section_dialogue=section_dialogue,
        )

    @classmethod
    def _validate_section_dialogue(
            cls,
            section: ContentSection,
            section_dialogue: list[dict[str, Any]],
            previous_dialogue: list[dict[str, Any]],
    ) -> dict[str, Any] | None:
        problems = []
        rewrite_instructions = []

        section_word_count = cls._estimate_dialogue_word_count(section_dialogue)
        target_words = int(section.target_words or 0)

        if len(section_dialogue) < cls.MIN_SECTION_TURN_COUNT:
            problems.append(
                f"Section is too short. It has {len(section_dialogue)} turns."
            )
            rewrite_instructions.append(
                "Rewrite the section with enough balanced turns between Olivia and William."
            )

        if target_words > 0:
            minimum_words = int(target_words * cls.MIN_SECTION_WORD_RATIO)
            rewrite_target_words = int(
                target_words * cls.TARGET_SECTION_WORD_RATIO_AFTER_REWRITE
            )

            if section_word_count < minimum_words:
                problems.append(
                    (
                        "Section is too short for its target. "
                        f"word_count={section_word_count}, "
                        f"target_words={target_words}, "
                        f"minimum_required={minimum_words}"
                    )
                )
                rewrite_instructions.extend(
                    [
                        (
                            f"Expand this section to at least {rewrite_target_words} words. "
                            "Do not summarize. Do not add filler."
                        ),
                        "Add concrete examples, natural co-host reactions, and useful learner-facing explanation.",
                        "Keep the same section goal and topic thread.",
                        "Do not end the episode early.",
                    ]
                )

        if cls._has_bad_speaker_run(section_dialogue):
            problems.append("One speaker talks too many times in a row.")
            rewrite_instructions.extend(
                [
                    "Rewrite with balanced turns between Olivia and William.",
                    "Do not let Olivia or William speak three times in a row.",
                    "Make the other host respond naturally before continuing.",
                ]
            )

        if cls._is_roleplay_section(section) and not cls._roleplay_has_valid_flow(
                section_dialogue
        ):
            problems.append("Role-play flow is broken or unclear.")
            rewrite_instructions.extend(
                [
                    "Rewrite the role-play with fixed roles.",
                    "Olivia must ask the learner-side question.",
                    "William must answer as the imagined local person or other role.",
                    "Roles must not switch.",
                    "The role-play must not start with the answer.",
                ]
            )

        if cls._is_clarification_section(section) and cls._starts_new_roleplay(
                section_dialogue
        ):
            problems.append("Clarification section starts another full role-play.")
            rewrite_instructions.extend(
                [
                    "Do not start another full role-play in the clarification section.",
                    "Use the same route or example and focus only on checking one unclear detail.",
                    "Use phrases like 'Could you repeat that, please?' or 'I just want to check.'",
                ]
            )

        if cls._is_final_section(section) and not cls._has_clear_outro(
                section_dialogue
        ):
            problems.append("Final section does not clearly close the episode.")
            rewrite_instructions.extend(
                [
                    "Add a clear warm outro in the final two turns.",
                    "One host should thank the listener.",
                    "The other host should close warmly without motivational filler.",
                ]
            )

        if not problems:
            return None

        return {
            "passes": False,
            "score": 3,
            "problems": problems,
            "rewrite_instructions": rewrite_instructions,
            "section_metrics": {
                "word_count": section_word_count,
                "target_words": target_words,
                "word_ratio": round(section_word_count / target_words, 3)
                if target_words > 0
                else None,
                "turn_count": len(section_dialogue),
                "target_turns": section.target_turns,
            },
        }

    @classmethod
    def _review_section(
            cls,
            llm: LLMService,
            content: Content,
            section: ContentSection,
            previous_dialogue: list[dict[str, Any]],
            section_dialogue: list[dict[str, Any]],
    ) -> dict[str, Any]:
        section.status = "reviewing"
        section.save(update_fields=["status", "updated_at"])

        cls._add_event(
            content=content,
            section=section,
            status="section_reviewing",
            message=f"Reviewing section {section.index}.",
        )

        review = llm.review_dialogue_section(
            content=content,
            previous_dialogue=previous_dialogue,
            current_section_dialogue=section_dialogue,
            section=cls._section_to_prompt_dict(section),
        )

        if not isinstance(review, dict):
            review = {
                "passes": False,
                "score": 0,
                "problems": ["Invalid review response."],
                "rewrite_instructions": ["Rewrite the section with clearer progress."],
            }

        cls._store_review(
            content=content,
            section=section,
            review=review,
            status="review_passed"
            if bool(review.get("passes", False))
            else "review_failed",
            message=f"Section {section.index} review completed.",
        )

        return review

    @classmethod
    def _store_review(
            cls,
            content: Content,
            section: ContentSection,
            review: dict[str, Any],
            status: str,
            message: str,
    ) -> None:
        review = review or {}
        review_score = cls._safe_int(review.get("score"), 0)
        review_passes = bool(review.get("passes", False))

        section.review = review
        section.review_score = review_score
        section.review_passes = review_passes
        section.status = status
        section.save(
            update_fields=[
                "review",
                "review_score",
                "review_passes",
                "status",
                "updated_at",
            ]
        )

        cls._add_event(
            content=content,
            section=section,
            status=status,
            message=message,
            metadata={
                "review_score": review_score,
                "review_passes": review_passes,
                "problems": review.get("problems", []),
                "rewrite_instructions": review.get("rewrite_instructions", []),
            },
        )

    @classmethod
    def _rewrite_section(
            cls,
            llm: LLMService,
            content: Content,
            section: ContentSection,
            previous_dialogue: list[dict[str, Any]],
            current_section_dialogue: list[dict[str, Any]],
            review: dict[str, Any],
    ) -> list[dict[str, Any]]:
        section.status = "rewriting"
        section.save(update_fields=["status", "updated_at"])

        cls._add_event(
            content=content,
            section=section,
            status="section_rewriting",
            message=f"Rewriting section {section.index}.",
            metadata={
                "review_score": section.review_score,
                "review_passes": section.review_passes,
                "problems": (review or {}).get("problems", []),
            },
        )

        valid_rewrite = []

        for attempt in range(1, cls.MAX_REWRITE_ATTEMPTS + 1):
            section.rewrite_attempts += 1
            section.save(update_fields=["rewrite_attempts", "updated_at"])

            rewritten_result = llm.rewrite_dialogue_section(
                content=content,
                section=cls._section_to_prompt_dict(section),
                previous_dialogue=previous_dialogue,
                current_section_dialogue=current_section_dialogue,
                review=review,
            )

            candidate_dialogue = cls._normalize_dialogue(
                (rewritten_result or {}).get("dialogue", [])
            )

            candidate_dialogue = cls._cleanup_section_dialogue(
                existing_dialogue=previous_dialogue,
                new_dialogue=candidate_dialogue,
                section=section,
            )

            if not candidate_dialogue:
                cls._add_event(
                    content=content,
                    section=section,
                    status="section_rewrite_empty_candidate",
                    message=f"Rewrite attempt {attempt} returned empty dialogue.",
                )
                continue

            validation_review = cls._validate_section_dialogue(
                section=section,
                section_dialogue=candidate_dialogue,
                previous_dialogue=previous_dialogue,
            )

            if validation_review is None:
                valid_rewrite = candidate_dialogue
                break

            cls._add_event(
                content=content,
                section=section,
                status="section_rewrite_validation_failed",
                message=f"Rewrite attempt {attempt} failed validation.",
                metadata={
                    "problems": validation_review.get("problems", []),
                    "rewrite_instructions": validation_review.get(
                        "rewrite_instructions",
                        [],
                    ),
                },
            )

            review = validation_review

        if not valid_rewrite:
            cls._add_event(
                content=content,
                section=section,
                status="section_rewrite_failed",
                message=(
                    f"All rewrite attempts for section {section.index} failed. "
                    "Keeping current section dialogue with warnings."
                ),
                metadata={
                    "rewrite_attempts": section.rewrite_attempts,
                    "strict_quality_gate": cls.STRICT_QUALITY_GATE,
                },
            )
            return []

        section.dialogue = valid_rewrite
        section.word_count = cls._estimate_dialogue_word_count(valid_rewrite)
        section.turn_count = len(valid_rewrite)
        section.status = "generated"
        section.save(
            update_fields=[
                "dialogue",
                "word_count",
                "turn_count",
                "status",
                "rewrite_attempts",
                "updated_at",
            ]
        )

        cls._add_event(
            content=content,
            section=section,
            status="section_rewritten",
            message=f"Section {section.index} rewritten successfully.",
            metadata={
                "word_count": section.word_count,
                "turn_count": section.turn_count,
                "rewrite_attempts": section.rewrite_attempts,
            },
        )

        return valid_rewrite

    @classmethod
    def _polish_and_store_final_dialogue(
            cls,
            llm: LLMService,
            content: Content,
    ) -> dict[str, Any]:
        content.status = "dialogue_polishing"
        content.save(update_fields=["status", "updated_at"])

        cls._add_event(
            content=content,
            status="dialogue_polishing",
            message="Final dialogue assembly started.",
            metadata={
                "use_final_polish_for_dialogue": cls.USE_FINAL_POLISH_FOR_DIALOGUE,
                "extract_learning_materials_with_llm": cls.EXTRACT_LEARNING_MATERIALS_WITH_LLM,
                "strict_quality_gate": cls.STRICT_QUALITY_GATE,
            },
        )

        merged_dialogue = cls._get_merged_ready_dialogue(content)

        if not merged_dialogue:
            raise ValueError("No section dialogue found for final assembly.")

        target_word_count = cls._target_word_count(content)

        final_dialogue = cls._normalize_dialogue(merged_dialogue)
        final_dialogue = cls._final_cleanup_dialogue(final_dialogue)

        learning_result = {
            "scene": cls._get_plan_scene(content),
            "dialogue": final_dialogue,
            "vocabulary": [],
            "useful_expressions": [],
            "grammar_notes": [],
        }

        if cls.EXTRACT_LEARNING_MATERIALS_WITH_LLM:
            try:
                polished = llm.polish_dialogue(
                    content=content,
                    dialogue=final_dialogue,
                    target_word_count=target_word_count,
                )

                polished = cls._normalize_polished_result(
                    polished=polished,
                    fallback_dialogue=final_dialogue,
                    fallback_scene=cls._get_plan_scene(content),
                )

                learning_result["scene"] = (
                        polished.get("scene") or cls._get_plan_scene(content)
                )
                learning_result["vocabulary"] = cls._normalize_learning_items(
                    polished.get("vocabulary", [])
                )
                learning_result["useful_expressions"] = cls._normalize_learning_items(
                    polished.get("useful_expressions", [])
                )
                learning_result["grammar_notes"] = cls._normalize_learning_items(
                    polished.get("grammar_notes", [])
                )

                if cls.USE_FINAL_POLISH_FOR_DIALOGUE:
                    polished_dialogue = cls._normalize_dialogue(
                        polished.get("dialogue", [])
                    )
                    polished_dialogue = cls._final_cleanup_dialogue(polished_dialogue)

                    polished_validation = cls._validate_final_dialogue(polished_dialogue)

                    if polished_dialogue and polished_validation is None:
                        final_dialogue = polished_dialogue
                        learning_result["dialogue"] = final_dialogue
                        cls._add_event(
                            content=content,
                            status="final_polish_dialogue_accepted",
                            message="Final polished dialogue accepted.",
                        )
                    else:
                        cls._add_event(
                            content=content,
                            status="final_polish_dialogue_rejected",
                            message="Final polished dialogue rejected by validation.",
                            metadata=polished_validation or {},
                        )

            except Exception as exc:
                cls._add_event(
                    content=content,
                    status="learning_material_extraction_failed",
                    message=str(exc),
                    metadata={
                        "fallback": "Saving dialogue without learning materials."
                    },
                )

        final_validation = cls._validate_final_dialogue(final_dialogue)

        if final_validation is not None:
            cls._add_event(
                content=content,
                status="final_dialogue_validation_warning",
                message="Final dialogue has validation warnings.",
                metadata=final_validation,
            )

        scene = learning_result.get("scene") or cls._get_plan_scene(content)

        ScriptDataService.update_for_content(
            content=content,
            scene=scene,
            dialogue=final_dialogue,
            source_type=ContentScript.SourceType.AI,
        )

        content.status = "dialogue_generated"
        content.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )

        LearningDataService.update_for_content(
            content=content,
            vocabulary=learning_result.get("vocabulary", []),
            grammar_notes=learning_result.get("grammar_notes", []),
            useful_expressions=learning_result.get("useful_expressions", []),
        )

        learning_payload = LearningDataService.get_payload_for_content(content)

        cls._add_event(
            content=content,
            status="final_dialogue_saved",
            message="Final dialogue saved from section merge.",
            metadata={
                "turn_count": len(final_dialogue),
                "word_count": cls._estimate_dialogue_word_count(final_dialogue),
                "has_validation_warning": final_validation is not None,
            },
        )

        script_payload = ScriptDataService.get_payload_for_content(content)
        learning_payload = LearningDataService.get_payload_for_content(content)

        return {
            "scene": script_payload["scene"],
            "dialogue": script_payload["dialogue"],
            "vocabulary": learning_payload["vocabulary"],
            "grammar_notes": learning_payload["grammar_notes"],
            "useful_expressions": learning_payload["useful_expressions"],
        }

    @classmethod
    def _validate_final_dialogue(
            cls,
            dialogue: list[dict[str, Any]],
    ) -> dict[str, Any] | None:
        problems = []

        if not dialogue:
            problems.append("Final dialogue is empty.")
            return {"problems": problems}

        if cls._has_bad_speaker_run(dialogue):
            problems.append(
                "Final dialogue has one speaker talking too many times in a row."
            )

        if not cls._has_clear_outro(dialogue[-6:]):
            problems.append("Final dialogue may not have a clear outro.")

        word_count = cls._estimate_dialogue_word_count(dialogue)

        if word_count < 250:
            problems.append(f"Final dialogue is very short. Word count: {word_count}.")

        if not problems:
            return None

        return {
            "problems": problems,
            "turn_count": len(dialogue),
            "word_count": word_count,
        }

    @classmethod
    def _section_to_prompt_dict(cls, section: ContentSection) -> dict[str, Any]:
        return {
            "index": section.index,
            "name": section.name,
            "goal": section.goal or "",
            "conversation_progression": section.conversation_progression or "",
            "concrete_progress": section.concrete_progress or "",
            "transition_from_previous": section.transition_from_previous or "",
            "target_words": section.target_words,
            "target_turns": section.target_turns,
            "new_information": section.new_information or [],
            "must_include_naturally": section.must_include_naturally or [],
            "avoid_repeating": section.avoid_repeating or [],
            "rules": section.rules or [],
        }

    @classmethod
    def _get_merged_ready_dialogue(cls, content: Content) -> list[dict[str, Any]]:
        merged = []

        allowed_statuses = ["ready", "ready_with_warnings"]

        sections = ContentSection.objects.filter(
            content=content,
            status__in=allowed_statuses,
        ).order_by("index")

        if cls.STRICT_QUALITY_GATE:
            sections = sections.filter(review_passes=True)

        if sections.count() < cls.FINAL_SECTION_INDEX:
            cls._add_event(
                content=content,
                status="final_merge_missing_sections",
                message=(
                    f"Expected {cls.FINAL_SECTION_INDEX} sections, found {sections.count()}."
                ),
                metadata={
                    "strict_quality_gate": cls.STRICT_QUALITY_GATE,
                    "allowed_statuses": allowed_statuses,
                },
            )

        for section in sections:
            section_dialogue = cls._normalize_dialogue(section.dialogue or [])

            section_dialogue = cls._remove_duplicate_turns(
                existing_dialogue=merged,
                new_dialogue=section_dialogue,
            )

            merged.extend(section_dialogue)

        return merged

    @staticmethod
    def _get_plan_scene(content: Content) -> str:
        try:
            return content.episode_plan.scene or ""
        except ContentEpisodePlan.DoesNotExist:
            return ""

    @classmethod
    def _has_bad_speaker_run(
            cls,
            dialogue: list[dict[str, Any]],
            max_run: int | None = None,
    ) -> bool:
        max_run = max_run or cls.MAX_SAME_SPEAKER_RUN

        last_speaker = None
        run_count = 0

        for item in dialogue or []:
            speaker = item.get("speaker")

            if speaker == last_speaker:
                run_count += 1
            else:
                last_speaker = speaker
                run_count = 1

            if run_count > max_run:
                return True

        return False

    @classmethod
    def _is_final_section(cls, section: ContentSection) -> bool:
        return section.index == cls.FINAL_SECTION_INDEX

    @staticmethod
    def _is_roleplay_section(section: ContentSection) -> bool:
        name = (section.name or "").lower()
        rules = " ".join(section.rules or []).lower()

        positive_markers = [
            "role_lock",
            "clean role-play",
            "clean roleplay",
            "fixed roles",
        ]

        return any(marker in name or marker in rules for marker in positive_markers)

    @staticmethod
    def _is_clarification_section(section: ContentSection) -> bool:
        name = (section.name or "").lower()

        return (
                "clarif" in name
                or "confusion" in name
                or "checking" in name
        )

    @classmethod
    def _roleplay_has_valid_flow(cls, dialogue: list[dict[str, Any]]) -> bool:
        if not dialogue:
            return False

        question_index = None

        for index, item in enumerate(dialogue):
            speaker = item.get("speaker")
            raw_text = item.get("text") or ""

            if speaker == "Olivia" and "?" in raw_text:
                question_index = index
                break

        if question_index is None:
            return False

        for item in dialogue[question_index + 1:]:
            if item.get("speaker") == "William":
                william_text = cls._normalize_text(item.get("text"))

                if cls._looks_like_route_answer(william_text):
                    return True

        return False

    @staticmethod
    def _looks_like_route_answer(text: str) -> bool:
        route_markers = [
            "go straight",
            "turn right",
            "turn left",
            "across from",
            "next to",
            "near",
            "two blocks",
            "one block",
            "bakery",
            "library",
            "bus stop",
        ]

        return any(marker in text for marker in route_markers)

    @classmethod
    def _starts_new_roleplay(cls, dialogue: list[dict[str, Any]]) -> bool:
        roleplay_markers = [
            "let's do another example",
            "let’s do another example",
            "let's try a quick role-play",
            "let’s try a quick role-play",
            "how about we try a quick role-play",
            "imagine i'm the local",
            "imagine i’m the local",
            "i'll play the local",
            "i’ll play the local",
        ]

        for item in dialogue or []:
            text = cls._normalize_text(item.get("text"))

            if any(marker in text for marker in roleplay_markers):
                return True

        return False

    @classmethod
    def _has_clear_outro(cls, dialogue: list[dict[str, Any]]) -> bool:
        if not dialogue:
            return False

        tail = dialogue[-6:]

        for item in tail:
            text = cls._normalize_text(item.get("text"))

            if any(pattern in text for pattern in cls.OUTRO_PATTERNS):
                return True

        return False

    @classmethod
    def _normalize_polished_result(
            cls,
            polished: Any,
            fallback_dialogue: list[dict[str, Any]],
            fallback_scene: str = "",
    ) -> dict[str, Any]:
        if not isinstance(polished, dict):
            polished = {}

        dialogue = cls._normalize_dialogue(
            polished.get("dialogue", fallback_dialogue)
        )

        if not dialogue:
            dialogue = cls._normalize_dialogue(fallback_dialogue)

        return {
            "scene": polished.get("scene") or fallback_scene or "",
            "dialogue": dialogue,
            "vocabulary": cls._normalize_learning_items(
                polished.get("vocabulary", [])
            ),
            "useful_expressions": cls._normalize_learning_items(
                polished.get("useful_expressions", [])
            ),
            "grammar_notes": cls._normalize_learning_items(
                polished.get("grammar_notes", [])
            ),
        }

    @classmethod
    def _normalize_dialogue(cls, dialogue: Any) -> list[dict[str, Any]]:
        normalized = []

        for item in dialogue or []:
            if not isinstance(item, dict):
                continue

            speaker = item.get("speaker")
            text = (item.get("text") or "").strip()

            if speaker not in cls.ALLOWED_SPEAKERS:
                continue

            if not text:
                continue

            text = cls._clean_text(text)

            if not text:
                continue

            emotion = item.get("emotion", "neutral")

            if emotion not in cls.ALLOWED_EMOTIONS:
                emotion = "neutral"

            try:
                pause = float(item.get("pause_after_seconds", 0.4))
            except (TypeError, ValueError):
                pause = 0.4

            pause = max(0.25, min(pause, 0.65))

            normalized.append(
                {
                    "speaker": speaker,
                    "text": text,
                    "emotion": emotion,
                    "pause_after_seconds": pause,
                }
            )

        return normalized

    @staticmethod
    def _normalize_learning_items(items: Any) -> list[dict[str, Any]]:
        if not isinstance(items, list):
            return []

        normalized = []

        for item in items:
            if not isinstance(item, dict):
                continue

            cleaned = {}

            for key, value in item.items():
                if value is None:
                    cleaned[key] = ""
                elif isinstance(value, str):
                    cleaned[key] = " ".join(value.strip().split())
                else:
                    cleaned[key] = value

            if cleaned:
                normalized.append(cleaned)

        return normalized

    @staticmethod
    def _clean_text(text: str) -> str:
        banned = ["hahaha", "haha", "hehe", "lol"]

        cleaned = text.strip()

        for word in banned:
            cleaned = cleaned.replace(word, "")
            cleaned = cleaned.replace(word.capitalize(), "")
            cleaned = cleaned.replace(word.upper(), "")

        return " ".join(cleaned.split())

    @classmethod
    def _cleanup_section_dialogue(
            cls,
            existing_dialogue: list[dict[str, Any]],
            new_dialogue: list[dict[str, Any]],
            section: ContentSection,
    ) -> list[dict[str, Any]]:
        is_final_section = section.index == cls.FINAL_SECTION_INDEX

        cleaned = cls._remove_duplicate_turns(
            existing_dialogue=existing_dialogue,
            new_dialogue=new_dialogue,
        )

        cleaned = cls._remove_overused_phrases(
            existing_dialogue=existing_dialogue,
            new_dialogue=cleaned,
            is_final_section=is_final_section,
        )

        cleaned = cls._remove_weak_filler_turns(
            new_dialogue=cleaned,
            is_final_section=is_final_section,
        )

        return cleaned

    @classmethod
    def _remove_duplicate_turns(
            cls,
            existing_dialogue: list[dict[str, Any]],
            new_dialogue: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        existing_texts = {
            cls._normalize_text(item.get("text"))
            for item in existing_dialogue or []
            if isinstance(item, dict)
        }

        cleaned = []

        for item in new_dialogue or []:
            text = cls._normalize_text(item.get("text"))

            if not text:
                continue

            if text in existing_texts:
                continue

            cleaned.append(item)
            existing_texts.add(text)

        return cleaned

    @classmethod
    def _remove_overused_phrases(
            cls,
            existing_dialogue: list[dict[str, Any]],
            new_dialogue: list[dict[str, Any]],
            is_final_section: bool = False,
    ) -> list[dict[str, Any]]:
        phrase_counts = cls._count_limited_phrases(existing_dialogue)
        cleaned = []

        for item in new_dialogue or []:
            text = cls._normalize_text(item.get("text"))

            if not text:
                continue

            if not is_final_section and cls._looks_like_premature_ending(text):
                continue

            should_skip = False

            for phrase, limit in cls.REPEATED_PHRASE_LIMITS.items():
                if phrase in text:
                    current_count = phrase_counts.get(phrase, 0)

                    if current_count >= limit:
                        should_skip = True
                        break

                    phrase_counts[phrase] = current_count + 1

            if should_skip:
                continue

            cleaned.append(item)

        return cleaned

    @classmethod
    def _remove_weak_filler_turns(
            cls,
            new_dialogue: list[dict[str, Any]],
            is_final_section: bool = False,
    ) -> list[dict[str, Any]]:
        if is_final_section:
            return new_dialogue

        cleaned = []

        for item in new_dialogue or []:
            text = cls._normalize_text(item.get("text"))

            if not text:
                continue

            if any(pattern in text for pattern in cls.WEAK_FILLER_PATTERNS):
                continue

            cleaned.append(item)

        return cleaned

    @classmethod
    def _final_cleanup_dialogue(
            cls,
            dialogue: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        cleaned = []
        seen_texts = set()
        phrase_counts = {}

        for item in dialogue or []:
            text = cls._normalize_text(item.get("text"))

            if not text:
                continue

            if text in seen_texts:
                continue

            skip = False

            for phrase, limit in cls.REPEATED_PHRASE_LIMITS.items():
                if phrase in text:
                    current = phrase_counts.get(phrase, 0)

                    if current >= limit:
                        skip = True
                        break

                    phrase_counts[phrase] = current + 1

            if skip:
                continue

            cleaned.append(item)
            seen_texts.add(text)

        return cleaned

    @classmethod
    def _count_limited_phrases(
            cls,
            dialogue: list[dict[str, Any]],
    ) -> dict[str, int]:
        counts = {}

        for item in dialogue or []:
            if not isinstance(item, dict):
                continue

            text = cls._normalize_text(item.get("text"))

            for phrase in cls.REPEATED_PHRASE_LIMITS:
                if phrase in text:
                    counts[phrase] = counts.get(phrase, 0) + 1

        return counts

    @classmethod
    def _looks_like_premature_ending(cls, text: str) -> bool:
        return any(
            pattern in text
            for pattern in cls.PREMATURE_ENDING_PATTERNS
        )

    @staticmethod
    def _add_event(
            content: Content,
            status: str,
            message: str | None = None,
            section: ContentSection | None = None,
            metadata: dict[str, Any] | None = None,
    ) -> None:
        ContentPipelineEvent.objects.create(
            content=content,
            section=section,
            status=status,
            message=message,
            metadata=metadata or {},
        )

    @classmethod
    def _mark_content_failed(cls, content: Content, exc: Exception) -> None:
        content.status = "failed"
        content.error_message = str(exc)
        content.save(update_fields=["status", "error_message", "updated_at"])

        ContentPipelineNotificationService.notify_pipeline_failed(
            content,
            error_message=str(exc),
        )

        cls._add_event(
            content=content,
            status="failed",
            message=str(exc),
        )

    @classmethod
    def _fail_section(
            cls,
            content: Content,
            section: ContentSection,
            message: str,
            review: dict[str, Any] | None = None,
    ) -> None:
        review = review or section.review or {}

        section.review = review
        section.review_score = cls._safe_int(review.get("score"), 0)
        section.review_passes = False
        section.status = "failed"
        section.error_message = message
        section.save(
            update_fields=[
                "status",
                "error_message",
                "review",
                "review_score",
                "review_passes",
                "updated_at",
            ]
        )

        cls._add_event(
            content=content,
            section=section,
            status="section_failed",
            message=message,
            metadata={"review": review},
        )

    @classmethod
    def _section_needs_rewrite(cls, review: dict[str, Any]) -> bool:
        if not isinstance(review, dict):
            return False

        passes = review.get("passes", True)
        score = review.get("score")

        if passes is False:
            return True

        try:
            score = int(score)
        except (TypeError, ValueError):
            return False

        return score < 7

    @staticmethod
    def _target_word_count(content: Content) -> int:
        if getattr(content, "target_word_count", None):
            return int(content.target_word_count)

        return PromptEngine.calculate_target_word_count(
            duration_minutes=int(content.duration_minutes),
            level=content.level,
        )

    @staticmethod
    def _estimate_dialogue_word_count(
            dialogue: list[dict[str, Any]],
    ) -> int:
        return PromptEngine.estimate_dialogue_word_count(dialogue)

    @staticmethod
    def _normalize_text(text: str) -> str:
        return " ".join((text or "").lower().strip().split())

    @staticmethod
    def _safe_int(value: Any, fallback: int = 0) -> int:
        try:
            return int(value)
        except (TypeError, ValueError):
            return fallback

    @staticmethod
    def _ensure_list(value: Any) -> list[Any]:
        if isinstance(value, list):
            return value

        if value is None:
            return []

        return [value]
