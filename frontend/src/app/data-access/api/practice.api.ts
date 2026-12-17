import { Observable } from 'rxjs';
import {
  Course,
  Question,
  Rubric,
  PracticeSession,
  Evaluation,
  ExtractedQuestion,
  QuestionExtractResult,
  InstructorPracticeRecord,
  MaeStatistics,
} from '../../shared/models';

export type PracticeTranscriptionStage = 'transcribing' | 'correcting';

export type PracticeTranscriptionStreamEvent =
  | { type: 'stage'; stage: PracticeTranscriptionStage; provider?: string }
  | { type: 'segment'; start: number; end: number; text: string }
  | { type: 'result'; status: string; jobId?: string };

export type PracticeEvaluationStage =
  | 'retrieving_rag'
  | 'grading_rubric'
  | 'verifying_citations'
  | 'saving_result';

export type PracticeEvaluationStreamEvent =
  | { type: 'stage'; stage: PracticeEvaluationStage }
  | { type: 'result'; status: string; jobId?: string; sessionId?: string; persisted?: boolean };

export abstract class PracticeApi {
  abstract getCourses(mineOnly?: boolean): Observable<Course[]>;
  abstract getQuestions(courseId?: string): Observable<Question[]>;
  abstract getQuestion(questionId: string): Observable<Question>;
  abstract createPracticeSession(questionId: string): Observable<PracticeSession>;
  abstract getPracticeSession(sessionId: string): Observable<PracticeSession>;
  abstract uploadAudio(sessionId: string, audioFile: Blob): Observable<PracticeSession>;
  abstract requestTranscription(sessionId: string): Observable<{ status: string; jobId?: string }>;
  requestTranscriptionStream?(sessionId: string): Observable<PracticeTranscriptionStreamEvent>;
  abstract saveConfirmedTranscript(
    sessionId: string,
    transcript: string,
  ): Observable<PracticeSession>;
  abstract requestEvaluation(
    sessionId: string,
  ): Observable<{ status: string; jobId?: string; sessionId?: string; persisted?: boolean }>;
  requestEvaluationStream?(sessionId: string): Observable<PracticeEvaluationStreamEvent>;
  abstract getEvaluation(sessionId: string): Observable<Evaluation>;
  abstract getPracticeHistory(userId?: string): Observable<PracticeSession[]>;
  abstract fetchProtectedAudioBlob(audioUrl: string): Observable<Blob>;
  abstract getInstructorPracticeRecords(
    courseId?: string,
    needsReviewOnly?: boolean,
  ): Observable<InstructorPracticeRecord[]>;
  abstract reviewPracticeRecord(
    recordId: string,
    instructorScore: number,
    instructorNotes: string,
  ): Observable<InstructorPracticeRecord>;
  abstract getInstructorMaeStats(courseId?: string): Observable<MaeStatistics>;
  abstract saveCourse(course: Partial<Course>): Observable<Course>;
  abstract deleteCourse(courseId: string): Observable<void>;
  abstract saveQuestion(question: Partial<Question>): Observable<Question>;
  abstract saveRubric(questionId: string, rubric: Rubric): Observable<Rubric>;
  abstract extractQuestionsFromFile(
    file: File,
    courseId?: string,
  ): Observable<QuestionExtractResult>;
  abstract commitBatchQuestions(
    courseId: string,
    questions: ExtractedQuestion[],
  ): Observable<{ success: boolean; importedCount: number; message: string }>;
  abstract downloadExcelTemplate(): Observable<Blob>;
}
