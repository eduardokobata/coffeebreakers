import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router-dom";

import { AuthProvider, HOME_BY_ROLE, useAuth } from "./auth";
import { Shell } from "./components/Layout";
import { LimitsWatcher } from "./components/LimitsWatcher";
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
import Login from "./pages/Login";
import { ClassPanel, TeacherClasses, TeacherStudent } from "./pages/professor/Classes";
import { HomeworkList, HomeworkNew, HomeworkView } from "./pages/professor/Homework";
import { GuardianChild, GuardianHome } from "./pages/responsavel/Guardian";
import { ReviewerHome } from "./pages/revisor/Reviewer";
import type { Role } from "./types";

const STUDENT_NAV = [
  { to: "/aluno", label: "Início", icon: "🏠", end: true },
  { to: "/aluno/trilhas/matematica", label: "Trilhas", icon: "🗺️" },
  { to: "/aluno/estudar", label: "Estudar", icon: "✏️" },
  { to: "/aluno/jogos", label: "Jogos", icon: "🎮" },
  { to: "/aluno/tarefas", label: "Tarefas", icon: "📚" },
];

const TEACHER_NAV = [
  { to: "/professor", label: "Turmas", icon: "🏫", end: true },
  { to: "/professor/tarefas", label: "Tarefas", icon: "📝" },
];

function RequireRole({ role }: { role: Role }) {
  const { me, loading } = useAuth();
  if (loading) return <Spinner />;
  if (!me) return <Navigate to="/login" replace />;
  if (me.user.role !== role) return <Navigate to={HOME_BY_ROLE[me.user.role]} replace />;
  return <Outlet />;
}

function StudentArea() {
  const { me } = useAuth();
  if (me?.student && !me.student.consent) {
    return (
      <Shell>
        <Card>
          <h1 className="text-xl font-bold">Quase lá! 👋</h1>
          <p className="mt-2 text-slate-700">
            Para você começar a estudar, {me.student.guardian_name} precisa autorizar o uso do app na conta de
            responsável. Assim que isso acontecer, é só entrar de novo.
          </p>
          <p className="mt-3 text-sm text-slate-500">Enquanto isso, nenhum dado seu é usado pelo app.</p>
        </Card>
      </Shell>
    );
  }
  return (
    <Shell nav={STUDENT_NAV}>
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
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Root />} />
          <Route path="/login" element={<Login />} />
          <Route element={<RequireRole role="aluno" />}>
            <Route element={<StudentArea />}>
              <Route path="/aluno" element={<Home />} />
              <Route path="/aluno/trilhas/:disciplina?" element={<Trilhas />} />
              <Route path="/aluno/no/:id" element={<NodePage />} />
              <Route path="/aluno/estudar" element={<Study />} />
              <Route path="/aluno/nivelamento" element={<Placement />} />
              <Route path="/aluno/jogos" element={<Games />} />
              <Route path="/aluno/jogos/:template/:mode/:node" element={<GamePlay />} />
              <Route path="/aluno/conquistas" element={<Achievements />} />
              <Route path="/aluno/tarefas" element={<HomeworkInbox />} />
              <Route path="/aluno/tarefas/:id" element={<HomeworkSolve />} />
            </Route>
          </Route>
          <Route element={<RequireRole role="responsavel" />}>
            <Route element={<Shell />}>
              <Route path="/responsavel" element={<GuardianHome />} />
              <Route path="/responsavel/filhos/:id" element={<GuardianChild />} />
            </Route>
          </Route>
          <Route element={<RequireRole role="professor" />}>
            <Route element={<Shell nav={TEACHER_NAV} />}>
              <Route path="/professor" element={<TeacherClasses />} />
              <Route path="/professor/turmas/:id" element={<ClassPanel />} />
              <Route path="/professor/alunos/:id" element={<TeacherStudent />} />
              <Route path="/professor/tarefas" element={<HomeworkList />} />
              <Route path="/professor/tarefas/nova" element={<HomeworkNew />} />
              <Route path="/professor/tarefas/:id" element={<HomeworkView />} />
            </Route>
          </Route>
          <Route element={<RequireRole role="admin_escola" />}>
            <Route element={<Shell />}>
              <Route path="/admin" element={<AdminHome />} />
            </Route>
          </Route>
          <Route element={<RequireRole role="revisor" />}>
            <Route element={<Shell />}>
              <Route path="/revisor" element={<ReviewerHome />} />
            </Route>
          </Route>
          <Route path="*" element={<Root />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
