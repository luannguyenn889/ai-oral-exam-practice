// Models defined according to KE_HOACH_FRONTEND_ANGULAR.md, QUY_TAC_THIET_KE_FE.md, and KE_HOACH_GIAO_DIEN_THEO_VAI_TRO_AI_RAG.md

export type PracticeStatus =
  | 'draft'
  | 'recording'
  | 'uploaded'
  | 'transcribing'
  | 'transcript_review'
  | 'grading'
  | 'completed'
  | 'transcription_failed'
  | 'grading_failed'
  | 'cancelled';

export type UserRole = 'student' | 'instructor' | 'admin';

export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  avatarUrl?: string;
  studentCode?: string;
  department?: string;
  hasPassword?: boolean;
}

export interface Course {
  id: string;
  code: string;
  name: string;
  description: string;
  instructorName?: string;
  questionCount: number;
  semester?: string;
  department?: string;
  topics?: string[];
  createdBy?: string;
}

export interface RubricCriterion {
  id: string;
  name: string;
  description: string;
  maxScore: number;
}

export interface Rubric {
  id: string;
  questionId: string;
  criteria: RubricCriterion[];
  totalScore: number;
  gradingInstructions?: string;
}

export interface Question {
  id: string;
  courseId: string;
  topic?: string;
  title: string;
  content: string;
  sampleAnswer?: string;
  rubric?: Rubric;
  timeLimitSeconds?: number;
  difficulty?: 'easy' | 'medium' | 'hard';
  tags?: string[];
  parentQuestionId?: string | null;
}

export interface ImportCriterion {
  name: string;
  description: string;
  maxScore: number;
}

export interface ExtractedQuestion {
  tempId: string;
  code: string;
  topic: string;
  title: string;
  content: string;
  sampleAnswer: string;
  difficulty: 'easy' | 'medium' | 'hard';
  timeLimitSeconds: number;
  parentCode?: string | null;
  isFollowup: boolean;
  tags: string[];
  criteria: ImportCriterion[];
  totalScore: number;
  gradingInstructions?: string;
  status: 'valid' | 'warning' | 'error';
  errors: string[];
  warnings: string[];
  aiGeneratedAnswer?: boolean;
  aiGeneratedRubric?: boolean;
  instructorApproved?: boolean;
  sourceCitations?: string[];
  sourceChunks?: RagChunkResult[];
}

export interface QuestionExtractResult {
  fileName: string;
  totalDetected: number;
  validCount: number;
  errorCount: number;
  warningCount: number;
  questions: ExtractedQuestion[];
}

export interface ErrorCitation {
  errorType: 'incorrect' | 'missing';
  studentClaim: string;
  correction: string;
  refIndex?: number | null;
  chunkId?: string | null;
  source: string;
  sectionTitle?: string;
  pageStart?: number | null;
  pageEnd?: number | null;
  evidenceQuote: string;
}

export interface CriterionEvaluation {
  criterionId: string;
  score: number;
  maxScore: number;
  evidence: string;
  missingOrIncorrect: string[];
  errorCitations?: ErrorCitation[];
  feedback: string;
}

export interface RagReference {
  chunkId: string;
  source: string;
  sectionTitle?: string;
  pageStart?: number | null;
  pageEnd?: number | null;
  retrievedBy: string;
  denseSim?: number | null;
  rrfScore: number;
  textPreview: string;
}

export interface Evaluation {
  totalScore: number;
  gradingInstructions?: string;
  maxScore: number;
  summary?: string;
  criteria: CriterionEvaluation[];
  strengths: string[];
  weaknesses?: string[];
  improvements: string[];
  uncertaintyNotes: string[];
  needsHumanReview: boolean;
  ragReferences?: RagReference[];
  llmModel?: string;
  embeddingModel?: string;
  processingTimeMs?: number;
}

export interface PracticeSession {
  id: string;
  questionId: string;
  courseId?: string;
  courseCode?: string;
  questionTitle?: string;
  courseName?: string;
  userId: string;
  status: PracticeStatus;
  audioDurationSeconds?: number;
  audioUrl?: string;
  rawTranscript?: string;
  transcript?: string;
  sttModel?: string;
  correctionModel?: string;
  isTranscriptConfirmed: boolean;
  evaluation?: Evaluation;
  reviewedByInstructor?: boolean;
  instructorScore?: number | null;
  instructorNotes?: string | null;
  reviewerName?: string | null;
  reviewedAt?: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface RagStatus {
  configuredEmbeddingProvider?: 'local' | 'e5-small' | 'gemini';
  configuredChunkingStrategy?: 'recursive' | 'semantic' | 'legacy';
  warnings?: string[];
  courseId: string;
  status: string;
  totalChunks: number;
  totalFiles: number;
  files: string[];
  embeddingProvider?: 'local' | 'e5-small' | 'gemini';
  embeddingModel: string;
  rerankerProvider?: 'minilm' | 'bge-m3';
  rerankerModel: string;
  chunkingStrategy?: string;
  hybridBm25Active: boolean;
  searchModesAvailable: string[];
  features: string[];
  error?: string | null;
}

export interface RagChunkResult {
  chunkId: string;
  source: string;
  courseId: string;
  index: number;
  text: string;
  retrievedBy: string;
  denseSim?: number | null;
  bm25Score?: number | null;
  rrfScore: number;
  rerankScore?: number | null;
  method: string;
  pageStart?: number | null;
  pageEnd?: number | null;
  startOffset?: number | null;
  endOffset?: number | null;
  matchedTerms?: string[];
}

export interface RagSearchResponse {
  courseId: string;
  queryText: string;
  cleanedQuery: string;
  searchMode: string;
  topK: number;
  results: RagChunkResult[];
  formattedContext: string;
}

export interface SuggestedRubricCriterion {
  name: string;
  description: string;
  maxScore: number;
}

export type AnswerStyleOption = 'short' | 'presentation' | 'detailed';

export interface RagSuggestAnswerResponse {
  courseId: string;
  answerStyle: AnswerStyleOption;
  sampleAnswer: string;
  suggestedCriteria: SuggestedRubricCriterion[];
  ragReferences: RagChunkResult[];
  usedChunkIds: string[];
  embeddingProvider?: string;
  embeddingModel?: string;
  rerankerProvider?: string;
  rerankerModel?: string;
  llmModel: string;
  status: 'ai_draft';
  notice: string;
  warnings?: string[];
}

export interface AiHealthStatus {
  status: string;
  service: string;
  version: string;
  defaultSttProvider: string;
  defaultSttModel?: string;
  sttDevice?: string;
  fasterWhisperInstalled?: boolean;
  defaultLlmModel: string;
  embeddingProvider: string;
  embeddingModel: string;
  geminiKeyConfigured: boolean;
  groqKeyConfigured: boolean;
}

export interface ApiError {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  timestamp: string;
}

export interface InstructorPracticeRecord {
  id: string;
  studentId: string;
  studentName: string;
  studentEmail: string;
  studentCode?: string | null;
  studentDepartment?: string | null;
  courseId?: string | null;
  courseCode?: string | null;
  courseName?: string | null;
  questionId?: string | null;
  questionTitle: string;
  status: string;
  transcript?: string | null;
  audioUrl?: string | null;
  totalScore?: number | null;
  maxScore: number;
  needsHumanReview: boolean;
  evaluation?: Evaluation | null;
  reviewedByInstructor: boolean;
  instructorScore?: number | null;
  instructorNotes?: string | null;
  reviewerName?: string | null;
  reviewedAt?: string | null;
  createdAt: string;
}

export interface DriveDocument {
  id: string;
  title: string;
  driveUrl: string;
  description?: string;
  courseId: string;
  createdAt: string;
}


export type StudentHintLevel = 'keywords' | 'outline';

export interface StudentHintResponse {
  courseId: string;
  hintLevel: StudentHintLevel;
  keywords: string[];
  outlineSteps: string[];
  studyReferences?: string[];
  notice: string;
  llmModel: string;
  warnings?: string[];
}


export interface RagChatCitation {
  source: string;
  sectionTitle?: string;
  pageStart?: number | null;
  pageEnd?: number | null;
  snippet?: string;
}

export interface RagChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: RagChatCitation[];
  usedRag?: boolean;
  courseId?: string | null;
  timestamp: string;
  isError?: boolean;
}

export interface RagChatResponse {
  reply: string;
  citations: RagChatCitation[];
  usedRag: boolean;
  courseId?: string | null;
  llmModel: string;
  warnings?: string[];
}

export interface MaeBucket {
  label: string;
  count: number;
  percent: number;
}

export interface CourseMaeBreakdown {
  courseId?: string | null;
  courseCode: string;
  courseName: string;
  reviewedCount: number;
  mae: number;
  bias: number;
  agreementWithin10Rate: number;
}

export interface MaeScorePair {
  recordId: string;
  studentName: string;
  courseCode: string;
  questionTitle: string;
  aiScore: number;
  instructorScore: number;
  diff: number;
  absDiff: number;
  reviewedAt?: string | null;
}

export interface MaeStatistics {
  totalRecords: number;
  reviewedCount: number;
  needsReviewCount: number;
  mae: number | null;
  bias: number | null;
  rmse: number | null;
  maxDeviation: number | null;
  agreementWithin05Rate: number | null;
  agreementWithin10Rate: number | null;
  distribution: MaeBucket[];
  byCourse: CourseMaeBreakdown[];
  pairs: MaeScorePair[];
}
