# apps/content/constants.py


class ContentStatus:
    CREATED = "created"
    PENDING = "pending"

    PLANNING = "planning"
    PLAN_GENERATED = "plan_generated"
    SECTIONS_GENERATING = "sections_generating"
    SECTIONS_GENERATED = "sections_generated"
    DIALOGUE_POLISHING = "dialogue_polishing"
    DIALOGUE_GENERATED = "dialogue_generated"

    MANUAL_CONVERSATION_VALIDATING = "manual_conversation_validating"
    MANUAL_CONVERSATION_READY = "manual_conversation_ready"
    WAITING_MANUAL_CONVERSATION = "waiting_manual_conversation"

    SCRIPT_QUALITY_CHECKED = "script_quality_checked"
    SCRIPT_QUALITY_PASSED = "script_quality_passed"
    SCRIPT_QUALITY_FAILED = "script_quality_failed"
    SCRIPT_QUALITY_BYPASSED = "script_quality_bypassed"
    WAITING_SCRIPT_REVIEW = "waiting_script_review"

    TIMELINE_GENERATING = "timeline_generating"
    TIMELINE_GENERATED = "timeline_generated"

    WAITING_AUDIO_APPROVAL = "waiting_audio_approval"
    AUDIO_APPROVED = "audio_approved"
    AUDIO_GENERATING = "audio_generating"
    AUDIO_GENERATED = "audio_generated"
    AUDIO_FAILED = "audio_failed"

    SUBTITLE_GENERATING = "subtitle_generating"
    SUBTITLE_GENERATED = "subtitle_generated"

    VIDEO_RENDERING = "video_rendering"
    VIDEO_RENDERED = "video_rendered"

    METADATA_GENERATING = "metadata_generating"
    METADATA_GENERATED = "metadata_generated"

    READY_FOR_EXPORT = "ready_for_export"

    DONE = "done"
    FAILED = "failed"


class PipelineStep:
    GENERATE_DIALOGUE = "generate_dialogue"
    VALIDATE_SCRIPT_QUALITY = "validate_script_quality"
    GENERATE_TIMELINE = "generate_timeline"
    WAIT_AUDIO_APPROVAL = "wait_audio_approval"
    GENERATE_AUDIO = "generate_audio"
    GENERATE_SUBTITLE = "generate_subtitle"
    RENDER_VIDEO = "render_video"
    GENERATE_METADATA = "generate_metadata"
    FINALIZE = "finalize"
    COMPLETE = "complete"
    WAIT_SCRIPT_REVIEW = "wait_script_review"