export type Role = "aluno" | "responsavel" | "professor" | "admin_escola";

export type NodeState =
  | "bloqueado"
  | "em_andamento"
  | "concluido"
  | "concluido_enfraquecendo"
  | "em_remediacao";

export interface User {
  id: string;
  name: string;
  email: string;
  role: Role;
  school_id: string | null;
  /** AAAA-MM-DD; informada no cadastro e nunca editada (null em contas antigas). */
  birth_date?: string | null;
}

export interface StudentSummary extends User {
  grade: number;
  guardian_id: string;
  guardian_name: string;
  consent: boolean;
  placement_status: "pendente" | "em_andamento" | "concluido";
  /** Chispas acumuladas. */
  xp: number;
  /** Foto de perfil do aluno: "<skin>-<p|f>". */
  avatar?: string;
}

export interface WhatsAppContact {
  configured: boolean;
  status: "pendente" | "vinculado" | "bloqueado" | null;
  phone: string | null;
  linked_at: string | null;
}

export interface WhatsAppPairingCode {
  code: string;
  expires_at: string;
  instruction: string;
}

export interface Me {
  user: User;
  student?: StudentSummary;
  children?: StudentSummary[];
}

export interface DemoTag {
  label: string;
  tone: "neutral" | "primary" | "accent";
}

export interface DemoAccount {
  email: string;
  name: string;
  role: Role;
  note: string;
  role_label?: string;
  tags?: DemoTag[];
}

export interface NodeRef {
  id: string;
  title: string;
  chapter?: string;
  discipline?: string;
}

export interface Prerequisite {
  id: string;
  title: string;
  cross_chapter: boolean;
  chapter: string;
}

export interface GraphNode {
  id: string;
  title: string;
  description: string;
  grade: number;
  grade_max: number;
  mapping_status: string;
  chapter_id: string;
  section_id: string;
  prerequisites: Prerequisite[];
  dependents: string[];
}

export interface TreeChapter {
  id: string;
  title: string;
  sections: { id: string; title: string; campo: string | null; nodes: GraphNode[] }[];
}

export interface NodeProgress {
  mastery: number;
  state: NodeState;
  provisional: boolean;
  confidence: "baixa" | "normal";
  attempts: number;
}

export interface Progress {
  student_id: string;
  nodes: Record<string, NodeProgress>;
  chapters: { id: string; title: string; discipline: string; mastery: number }[];
}

export interface ChapterRank {
  id: string;
  title: string;
  discipline: string;
  order: number;
  mastery: number;
  rank: { level: number; title: string; progress: number };
}

export interface ReviewStep {
  node_id: string;
  title: string;
  chapter: string;
  kind: "revisao" | "retorno";
  done: boolean;
  attempts: number;
}

export interface Diagnosis {
  id: string;
  status: "investigando" | "revisao" | "concluido";
  target: NodeRef;
  gaps: NodeRef[];
  skipped: string[];
  probes_done: number;
  max_questions: number;
  steps: ReviewStep[];
  current_step: number | null;
}

export interface Dashboard {
  student: StudentSummary;
  avatar: string;
  streak: number;
  level: { level: number; xp_in_level: number; xp_to_next: number };
  chapters: ChapterRank[];
  states: Record<string, Partial<Record<NodeState, number>>>;
  review: Diagnosis | null;
  next_node: NodeRef | null;
}

export interface ContentItem {
  id: string;
  node_id: string;
  kind: string;
  variant: string | null;
  requested_variant: string | null;
  fallback: boolean;
  body: string;
  trust: string;
  label: string;
  generated_by: string;
}

export interface Question {
  id: string;
  stem: string;
  kind: "multipla_escolha" | "numerica";
  options: string[] | null;
  difficulty: number;
  source: string;
  skills: { node_id: string; title: string; weight: number }[];
}

export type ActivityKind =
  | "questao"
  | "sondagem"
  | "revisao"
  | "retorno"
  | "nivelamento_pendente"
  | "bloqueado"
  | "pausa"
  | "fim";

export interface Activity {
  kind: ActivityKind;
  context?: "estudo" | "diagnostico" | "revisao";
  node?: NodeRef;
  question?: Question;
  explanation?: ContentItem | null;
  diagnosis?: Diagnosis;
  banner?: string;
  message?: string;
  missing?: NodeRef[];
  state?: NodeState;
}

export interface AnswerResult {
  correct: boolean;
  expected: string;
  solution: string | null;
  updates: { node_id: string; title: string; before: number; after: number; state: NodeState }[];
  completed: NodeRef[];
  unlocked: NodeRef[];
  xp_gained: number;
  xp_total: number;
  diagnosis_started?: boolean;
  diagnosis?: Diagnosis | null;
  new_badges?: NewBadge[];
  streak?: number;
}

/** Tira-dúvidas pós-erro (POST /api/tutor). */
export interface TutorTurn {
  role: "aluno" | "tutor";
  text: string;
}

export interface TutorReply {
  reply: string;
  node_id: string;
  generated_by: string;
  fallback: boolean;
  label: string;
}

export interface NodePage extends GraphNode {
  chapter: string;
  mastery: number;
  state: NodeState;
  provisional: boolean;
  confidence: "baixa" | "normal";
  attempts: number;
  prerequisite_status: { id: string; title: string; mastery: number; state: NodeState; chapter: string }[];
  explanation: ContentItem;
  example: ContentItem | null;
  variants: string[];
  can_practice: boolean;
}

export interface PlacementState {
  id: string;
  status: "em_andamento" | "concluido";
  total: number;
  quick: boolean;
  answered: number;
  question: Question | null;
  node?: NodeRef;
}

export interface PlacementSummary {
  answered: number;
  correct: number;
  provisionally_completed: Record<string, number>;
  message: string;
}

export interface NewBadge {
  id: string;
  title: string;
  icon: string;
  description: string;
}

export interface GameInfo {
  template_id: string;
  mode: string;
  node_id: string;
  title: string;
  mechanic: string;
  mode_label: string;
  node_title: string;
  discipline: string;
  available?: boolean;
  state?: NodeState;
  plays?: number;
}

export interface GameSession extends GameInfo {
  session_id: string;
  status: string;
  level: number;
  public: Record<string, unknown>;
  guesses: string[];
  trust: string;
  label: string;
}

export interface GameFinish {
  score: number;
  summary: string;
  items: Record<string, unknown>[];
  xp_gained: number;
  xp_total: number;
  update: { node_id: string; before: number; after: number };
  challenge: Question;
  new_badges: NewBadge[];
  streak: number;
}

export interface SkinInfo {
  id: string;
  name: string;
  /** Total de Chispas que libera a skin. */
  chispas: number;
  level: number;
  unlocked: boolean;
  missing: number;
}

export interface Achievements {
  streak: number;
  /** Chispas acumuladas (o backend ainda chama de xp). */
  xp: number;
  level: { level: number; xp_in_level: number; xp_to_next: number };
  badges: (NewBadge & { goal: number; value: number; earned: boolean; earned_at: string | null })[];
  /** Foto de perfil: "<skin>-<p|f>". */
  avatar: string;
  skins: SkinInfo[];
}

export interface Limits {
  enabled: boolean;
  daily_cap_min: number;
  break_every_min: number;
  minutes_today: number;
  cap_reached: boolean;
  break_due: boolean;
}

export interface ClassMember extends StudentSummary {}

export interface SchoolStudent extends StudentSummary {
  classes: string[];
}

export interface SchoolClassInfo {
  id: string;
  name: string;
  grade: number;
  max_size: number;
  teacher: User | null;
  members: ClassMember[];
}

export interface HomeworkSummary {
  id: string;
  title: string;
  instructions: string | null;
  source: string;
  due_date: string | null;
  created_at: string;
  class: { id: string; name: string } | null;
  items: number;
  targets: number;
  completed: number;
  started: number;
  correct_rate: number | null;
  label: string;
}

export interface SkillRef {
  node_id: string;
  title?: string;
  weight: number;
}

export interface HomeworkItemDraft {
  stem: string;
  kind: "multipla_escolha" | "numerica";
  options: string[] | null;
  answer: string | null;
  difficulty: number;
  skills: SkillRef[];
}

export interface HomeworkDetail extends HomeworkSummary {
  ocr_text: string | null;
  students: { id: string; name: string }[];
  questions: (HomeworkItemDraft & {
    id: string;
    position: number;
    results: Record<string, { response: string; correct: boolean }>;
    correct_rate: number | null;
  })[];
}

export interface PersonRef {
  id: string;
  name: string;
  avatar: string;
}

export interface ClassStudentRow {
  id: string;
  name: string;
  /** Chispas acumuladas. */
  xp: number;
  /** Foto de perfil do aluno: "<skin>-<p|f>". */
  avatar: string;
  placement_status: string;
  chapters: Record<string, number>;
  mastery_avg: number;
  completed_nodes: number;
  remediation_nodes: number;
  days_since_last_activity: number | null;
  open_review: string | null;
  /** Habilidades liberadas com domínio baixo/intermediário fora do reforço. */
  risk_nodes: number;
  at_risk: boolean;
  /** Muitas tentativas num mesmo nó, nos últimos 30 dias, sem concluir. */
  stuck: { node_id: string; title: string; attempts: number; mastery: number }[];
  active_days_week: number;
  homework: { assigned: number; completed: number };
  whatsapp: string | null;
}

export interface NodeRefShort {
  id: string;
  title: string;
  chapter: string;
}

export interface ClassDashboard {
  class: { id: string; name: string; grade: number; size: number; consented: number; max_size: number };
  chapters: {
    id: string;
    title: string;
    discipline: string;
    class_mastery: number;
    min: number;
    max: number;
    below_low: number;
  }[];
  students: ClassStudentRow[];
  gaps: {
    node_id: string;
    title: string;
    chapter: string;
    students: string[];
    people: PersonRef[];
    count: number;
    from_diagnosis: number;
    in_remediation: number;
  }[];
  bottlenecks: { base: NodeRefShort; count: number; people: PersonRef[]; targets: NodeRefShort[]; cross_chapter: boolean }[];
  skills: (NodeRefShort & { count: number; share: number; people: PersonRef[] })[];
  regularity: { label: string; students: number }[];
  homework_adherence: { assigned: number; completed: number; rate: number | null; overdue: number };
  status: {
    placement_done: number;
    placement_pending: number;
    consent_pending: number;
    consent_pending_names: string[];
    whatsapp_linked: number;
  };
  thresholds: { low: number; intermediate: number; stuck_attempts: number };
  homeworks: HomeworkSummary[];
}

export interface StudentHomework {
  id: string;
  title: string;
  teacher: string;
  due_date: string | null;
  items: number;
  answered: number;
  correct: number;
  label: string;
}

export interface StudentHomeworkDetail {
  id: string;
  title: string;
  instructions: string | null;
  teacher: string;
  due_date: string | null;
  label: string;
  trust: string;
  questions: {
    id: string;
    position: number;
    stem: string;
    kind: "multipla_escolha" | "numerica";
    options: string[] | null;
    difficulty: number;
    skills: SkillRef[];
    answered: boolean;
    response: string | null;
    correct: boolean | null;
    expected: string | null;
  }[];
}

export interface ReviewFlag {
  id: string;
  reason: string | null;
  created_at: string;
  reporter_role: string | null;
}

export interface ReviewQueue {
  content: {
    id: string;
    node: NodeRef;
    kind: string;
    variant: string | null;
    body: string;
    trust: string;
    label: string;
    generated_by: string;
    usage_count: number;
    notes: string | null;
    flags: ReviewFlag[];
    can_change: boolean;
  }[];
  questions: { id: string; stem: string; options: string[] | null; answer: string; status: string; source: string; skills: NodeRef[]; flags: ReviewFlag[] }[];
  minigames: { id: string; template_id: string; mode: string; level: number; node: NodeRef; title: string; params: Record<string, unknown>; play_count: number }[];
  auto_rejected: { id: string; node: NodeRef; variant: string; body: string; notes: string; generated_by: string }[];
  counts: Record<string, number>;
}

export type GeneratedQuestionStatus = "em_revisao" | "reprovada_verificacao" | "aprovado" | "rejeitada";

export interface GeneratedQuestion {
  id: string;
  stem: string;
  kind: "multipla_escolha" | "numerica";
  options: string[] | null;
  answer: string;
  solution: string | null;
  difficulty: number;
  status: GeneratedQuestionStatus;
  source: string;
  node: NodeRef;
  generated_by: string;
  problems: string[];
  review_note: string | null;
  created_at: string;
  can_decide: boolean;
}

export interface GenerationResult {
  provider: string;
  requested: number;
  in_review: number;
  auto_rejected: number;
  items: GeneratedQuestion[];
}

export interface ContentPackage {
  node: NodeRef;
  discipline: string;
  mapping_status: string;
  status: string;
  justification: string | null;
  coverage: { levels: number[]; launchable: boolean; questions: number };
  content: Record<string, number>;
  open_flags: number;
}

export interface GraphProposal {
  id: string;
  kind: string;
  prerequisite: NodeRef;
  dependent: NodeRef;
  cross_chapter: boolean;
  rationale: string;
  evidence_count: number;
  proposed_by: string;
  status: string;
  review_note: string | null;
  applied: boolean;
}

export interface EngagementMetrics {
  days: number;
  students: number;
  features: { feature: string; events: number; students: number }[];
  weekly_active: { week_start: string; active: number; total: number; rate: number }[];
  games: { template_id: string; plays: number; avg_score: number }[];
  badges: Record<string, number>;
  caveat: string;
}

export interface ConsentTerms {
  version: string;
  title: string;
  items: string[];
}

export interface ReportData {
  id: string;
  student_id: string;
  audience: "aluno" | "responsavel" | "professor";
  day: string;
  text: string;
  generator: string;
  generator_label: string;
  problems: string[];
  created_at: string;
}
