from rest_framework.exceptions import APIException


class ManualConversationScriptGenerationNotAllowed(APIException):
    status_code = 400
    default_detail = (
        "This content uses manual_conversation pipeline. "
        "Submit manual conversation instead of generating AI script."
    )
    default_code = "manual_conversation_script_generation_not_allowed"


class ManualConversationPipelineStartNotAllowed(APIException):
    status_code = 400
    default_detail = (
        "This content uses manual_conversation pipeline. "
        "Use /manual-conversation/start-pipeline/ endpoint."
    )
    default_code = "manual_conversation_pipeline_start_not_allowed"


class InvalidManualConversationContent(APIException):
    status_code = 400
    default_detail = "This content is not configured for manual_conversation pipeline."
    default_code = "invalid_manual_conversation_content"


class ManualConversationMissing(APIException):
    status_code = 400
    default_detail = (
        "Manual conversation is missing. "
        "Submit manual conversation before starting pipeline."
    )
    default_code = "manual_conversation_missing"


class SceneMissing(APIException):
    status_code = 400
    default_detail = "Scene is missing. Submit manual conversation before starting pipeline."
    default_code = "scene_missing"


class ContentNotReadyForYouTubeUpload(APIException):
    status_code = 400
    default_detail = "Content must be done before YouTube upload can start."
    default_code = "content_not_ready_for_youtube_upload"


class ContentVideoPathMissing(APIException):
    status_code = 400
    default_detail = "Content has no generated video_path."
    default_code = "content_video_path_missing"


class ContentAlreadyUploadedToYouTube(APIException):
    status_code = 409
    default_detail = "Content has already been uploaded to YouTube."
    default_code = "content_already_uploaded_to_youtube"