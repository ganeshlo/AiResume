import client from './client';

/** AI engine endpoints (Gemini-backed, with offline fake-mode fallbacks). */
export const aiApi = {
  // Draft a tailored cover letter for a job application.
  // payload: { job_id, resume_id?, tone? }
  coverLetter:    (payload) => client.post('/ai/cover-letter/', payload),

  // Structured résumé feedback. payload: { resume_id, target_role? }
  resumeFeedback: (payload) => client.post('/ai/resume/feedback/', payload),

  // Floating assistant chatbot. payload: { messages: [{role, content}] }
  chat:           (payload) => client.post('/ai/chat/', payload),
};
