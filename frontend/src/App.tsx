import { useEffect, useRef, type ReactNode } from "react";
import { BrowserRouter, Link, Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";

import { AuthProvider, HOME_BY_ROLE, useAuth } from "./auth";
import {
  IconBook,
  IconChecklist,
  IconClass,
  IconGame,
  IconHome,
  IconPath,
  IconPencil,
  IconUsers,
} from "./components/icons";
import { Shell } from "./components/Layout";
import { LimitsWatcher } from "./components/LimitsWatcher";
import { Chispas } from "./components/Marco";
import { Card, Spinner } from "./components/ui";
import Achievements from "./pages/aluno/Achievements";
import GamePlay from "./pages/aluno/GamePlay";
import Games from "./pages/aluno/Games";
import Home from "./pages/aluno/Home";
import NodePage from "./pages/aluno/NodePage";
import Placement from "./pages/aluno/Placement";
import Study from "./pages/aluno/Study";
import Trilhas from "./pages/aluno/Trilhas";
import { HomeworkInbox, HomeworkSolve } from "./pages/aluno/StudentHomework";
import { AdminHome } from "./pages/admin/Admin";
import Faq from "./pages/Faq";
import Login from "./pages/Login";
import Settings from "./pages/Settings";
import Sobre from "./pages/Sobre";
import { ClassPanel } from "./pages/professor/ClassPanel";
import { TeacherClasses, TeacherStudent } from "./pages/professor/Classes";
import { HomeworkList, HomeworkNew, HomeworkView } from "./pages/professor/Homework";
import { GuardianChild, GuardianHome } from "./pages/responsavel/Guardian";
import { ContentReview } from "./pages/professor/Review";
import { TeacherStudents } from "./pages/professor/Students";
import { PreferencesProvider } from "./preferences";
import { ThemeProvider } from "./theme";
import { useApi } from "./hooks";
import type { Me, Role, StudentHomework } from "./types";

const STUDENT_NAV = [
  { to: "/aluno", label: "Início", icon: <IconHome />, end: true },
  { to: "/aluno/trilhas/matematica", label: "Trilhas", icon: <IconPath /> },
  { to: "/aluno/estudar", label: "Estudar", icon: <IconPencil /> },
  { to: "/aluno/jogos", label: "Jogos", icon: <IconGame /> },
  { to: "/aluno/tarefas", label: "Tarefas", icon: <IconBook /> },
];

const TEACHER_NAV = [
  { to: "/professor", label: "Turmas", icon: <IconClass />, end: true },
  { to: "/professor/alunos", label: "Alunos", icon: <IconUsers />, end: true },
  { to: "/professor/tarefas", label: "Tarefas", icon: <IconBook /> },
  { to: "/professor/revisao", label: "Revisão", icon: <IconChecklist /> },
];

function RequireRole({ role }: { role: Role }) {
  const { me, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Spinner />;
  if (!me) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  if (me.user.role !== role) return <Navigate to={HOME_BY_ROLE[me.user.role]} replace />;
  return <Outlet />;
}

/** Coluna de leitura para as telas do aluno que não usam a largura toda. */
function Column({ children }: { children: ReactNode }) {
  return <div className="mx-auto max-w-3xl">{children}</div>;
}

/** Configurações: qualquer conta logada, com a navegação do próprio cargo. */
function SettingsArea() {
  const { me, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Spinner />;
  if (!me) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  const role = me.user.role;
  const nav = role === "aluno" && me.student?.consent ? STUDENT_NAV : role === "professor" ? TEACHER_NAV : undefined;
  return (
    <Shell nav={nav} wide={role === "professor" || role === "admin_escola"}>
      <Settings />
    </Shell>
  );
}

function StudentArea() {
  const { me } = useAuth();
  if (me?.student && !me.student.consent) {
    return (
      <Shell>
        <Card className="p-6">
          <h1 className="text-2xl font-semibold text-ink">Falta a autorização de {me.student.guardian_name}</h1>
          <p className="mt-3 leading-relaxed text-ink-muted">
            Sua conta está vinculada a {me.student.guardian_name}. Peça para entrar no Marco como responsável e autorizar o
            seu acesso. Depois disso, é só entrar de novo para começar o nivelamento.
          </p>
          <p className="mt-3 text-sm text-ink-muted">Até a autorização, o Marco não registra nada do seu estudo.</p>
        </Card>
      </Shell>
    );
  }
  return <StudentShell />;
}

/**
 * Moldura do aluno: as Chispas ficam sempre à vista (levam às Conquistas) e a aba Tarefas mostra
 * quantas faltam. Os dois números são relidos a cada troca de tela, então refletem o que acabou de acontecer.
 */
function StudentShell() {
  const { pathname } = useLocation();
  const profile = useApi<Me>("/api/auth/me");
  const homework = useApi<StudentHomework[]>("/api/aluno/tarefas");
  const reloadProfile = profile.reload;
  const reloadHomework = homework.reload;
  const lastPath = useRef(pathname);
  useEffect(() => {
    if (lastPath.current === pathname) return; // a primeira leitura já vem do useApi
    lastPath.current = pathname;
    reloadProfile();
    reloadHomework();
  }, [pathname, reloadProfile, reloadHomework]);

  const pending = (homework.data ?? []).filter((h) => h.answered < h.items).length;
  const nav = STUDENT_NAV.map((item) => (item.to === "/aluno/tarefas" ? { ...item, badge: pending } : item));
  const xp = profile.data?.student?.xp;
  const status =
    xp === undefined ? null : (
      <Link
        to="/aluno/conquistas"
        aria-label={`${xp} Chispas: ver conquistas`}
        className="m-btn mr-1 hidden items-center rounded-full border border-accent/30 bg-accent-soft px-3 py-1.5 text-sm font-semibold text-ink hover:border-accent/60 sm:inline-flex"
      >
        <Chispas value={xp} />
      </Link>
    );
  return (
    <Shell nav={nav} wide glow status={status}>
      <LimitsWatcher />
      <Outlet />
    </Shell>
  );
}

function Root() {
  const { me, loading } = useAuth();
  if (loading) return <Spinner />;
  return <Navigate to={me ? HOME_BY_ROLE[me.user.role] : "/login"} replace />;
}

export default function App() {
  return (
    <ThemeProvider>
    <PreferencesProvider>
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Root />} />
          <Route path="/login" element={<Login mode="entrar" />} />
          <Route path="/cadastro" element={<Login mode="cadastro" />} />
          <Route path="/sobre" element={<Sobre />} />
          <Route path="/faq" element={<Faq />} />
          <Route path="/configuracoes" element={<SettingsArea />} />
          <Route element={<RequireRole role="aluno" />}>
            <Route element={<StudentArea />}>
              <Route path="/aluno" element={<Home />} />
              <Route path="/aluno/trilhas/:disciplina?" element={<Trilhas />} />
              <Route path="/aluno/no/:id" element={<Column><NodePage /></Column>} />
              <Route path="/aluno/estudar" element={<Study />} />
              <Route path="/aluno/nivelamento" element={<Column><Placement /></Column>} />
              <Route path="/aluno/jogos" element={<Games />} />
              <Route path="/aluno/jogos/:template/:mode/:node" element={<Column><GamePlay /></Column>} />
              <Route path="/aluno/conquistas" element={<Column><Achievements /></Column>} />
              <Route path="/aluno/tarefas" element={<HomeworkInbox />} />
              <Route path="/aluno/tarefas/:id" element={<Column><HomeworkSolve /></Column>} />
            </Route>
          </Route>
          <Route element={<RequireRole role="responsavel" />}>
            <Route element={<Shell />}>
              <Route path="/responsavel" element={<GuardianHome />} />
              <Route path="/responsavel/filhos/:id" element={<GuardianChild />} />
            </Route>
          </Route>
          <Route element={<RequireRole role="professor" />}>
            <Route element={<Shell nav={TEACHER_NAV} wide />}>
              <Route path="/professor" element={<TeacherClasses />} />
              <Route path="/professor/alunos" element={<TeacherStudents />} />
              <Route path="/professor/revisao" element={<ContentReview />} />
              <Route path="/professor/turmas/:id" element={<ClassPanel />} />
              <Route path="/professor/alunos/:id" element={<TeacherStudent />} />
              <Route path="/professor/tarefas" element={<HomeworkList />} />
              <Route path="/professor/tarefas/nova" element={<HomeworkNew />} />
              <Route path="/professor/tarefas/:id" element={<HomeworkView />} />
            </Route>
          </Route>
          <Route element={<RequireRole role="admin_escola" />}>
            <Route element={<Shell wide />}>
              <Route path="/escola" element={<AdminHome />} />
            </Route>
          </Route>
          {/* Endereços antigos: a gestão virou /escola e a revisão foi para o professor. */}
          <Route path="/admin" element={<Navigate to="/escola" replace />} />
          <Route path="/revisor" element={<Navigate to="/professor/revisao" replace />} />
          <Route path="*" element={<Root />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
    </PreferencesProvider>
    </ThemeProvider>
  );
}
