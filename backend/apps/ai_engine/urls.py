from django.urls import path

from .views import ChatView, CoverLetterView, JDGenerateView, ResumeFeedbackView

app_name = "ai_engine"

urlpatterns = [
    path("resume/feedback/", ResumeFeedbackView.as_view(), name="resume_feedback"),
    path("jd/generate/",     JDGenerateView.as_view(),     name="jd_generate"),
    path("cover-letter/",    CoverLetterView.as_view(),    name="cover_letter"),
    path("chat/",            ChatView.as_view(),           name="chat"),
]
