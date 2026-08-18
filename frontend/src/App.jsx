import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { CareerProvider } from "./context/CareerContext";
import ProtectedRoute from "./components/ProtectedRoute";
import AppShell from "./components/AppShell";
import Loader from "./components/Loader";

import Login from "./pages/Login";
import Register from "./pages/Register";

import StudentDashboard from "./pages/student/Dashboard";
import StudentNotices from "./pages/student/Notices";
import StudentAttendance from "./pages/student/Attendance";
import StudentDisputes from "./pages/student/Disputes";
import StudentCoach from "./pages/student/Coach";
import StudentRisk from "./pages/student/Risk";
import StudentCareer from "./pages/student/Career";
import StudentChallenge from "./pages/student/Challenge";
import StudentResume from "./pages/student/Resume";
import StudentInterview from "./pages/student/Interview";
import StudentSkillPassport from "./pages/student/SkillPassport";
import StudentOpportunities from "./pages/student/Opportunities";
import StudentFeedback from "./pages/student/Feedback";
import StudentProfile from "./pages/student/Profile";

import FacultyDashboard from "./pages/faculty/Dashboard";
import FacultyAttendance from "./pages/faculty/Attendance";
import FacultyDisputes from "./pages/faculty/Disputes";

import AdminDashboard from "./pages/admin/Dashboard";
import AdminUsers from "./pages/admin/Users";
import AdminFeedback from "./pages/admin/Feedback";
import AdminOpportunities from "./pages/admin/Opportunities";

import NoticesManage from "./pages/shared/NoticesManage";

function RootRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <Loader full />;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={`/${user.role}`} replace />;
}

function Shell({ children }) {
  return <AppShell>{children}</AppShell>;
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <CareerProvider>
        <Routes>
          <Route path="/" element={<RootRedirect />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          {/* Student */}
          <Route path="/student" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentDashboard /></Shell></ProtectedRoute>} />
          <Route path="/student/notices" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentNotices /></Shell></ProtectedRoute>} />
          <Route path="/student/attendance" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentAttendance /></Shell></ProtectedRoute>} />
          <Route path="/student/disputes" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentDisputes /></Shell></ProtectedRoute>} />
          <Route path="/student/coach" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentCoach /></Shell></ProtectedRoute>} />
          <Route path="/student/risk" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentRisk /></Shell></ProtectedRoute>} />
          <Route path="/student/career" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentCareer /></Shell></ProtectedRoute>} />
          <Route path="/student/challenge" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentChallenge /></Shell></ProtectedRoute>} />
          <Route path="/student/resume" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentResume /></Shell></ProtectedRoute>} />
          <Route path="/student/interview" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentInterview /></Shell></ProtectedRoute>} />
          <Route path="/student/skill-passport" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentSkillPassport /></Shell></ProtectedRoute>} />
          <Route path="/student/opportunities" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentOpportunities /></Shell></ProtectedRoute>} />
          <Route path="/student/feedback" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentFeedback /></Shell></ProtectedRoute>} />
          <Route path="/student/profile" element={<ProtectedRoute allowedRoles={["student"]}><Shell><StudentProfile /></Shell></ProtectedRoute>} />

          {/* Faculty */}
          <Route path="/faculty" element={<ProtectedRoute allowedRoles={["faculty"]}><Shell><FacultyDashboard /></Shell></ProtectedRoute>} />
          <Route path="/faculty/attendance" element={<ProtectedRoute allowedRoles={["faculty"]}><Shell><FacultyAttendance /></Shell></ProtectedRoute>} />
          <Route path="/faculty/disputes" element={<ProtectedRoute allowedRoles={["faculty"]}><Shell><FacultyDisputes /></Shell></ProtectedRoute>} />
          <Route path="/faculty/notices" element={<ProtectedRoute allowedRoles={["faculty"]}><Shell><NoticesManage /></Shell></ProtectedRoute>} />

          {/* Admin */}
          <Route path="/admin" element={<ProtectedRoute allowedRoles={["admin"]}><Shell><AdminDashboard /></Shell></ProtectedRoute>} />
          <Route path="/admin/notices" element={<ProtectedRoute allowedRoles={["admin"]}><Shell><NoticesManage /></Shell></ProtectedRoute>} />
          <Route path="/admin/users" element={<ProtectedRoute allowedRoles={["admin"]}><Shell><AdminUsers /></Shell></ProtectedRoute>} />
          <Route path="/admin/feedback" element={<ProtectedRoute allowedRoles={["admin"]}><Shell><AdminFeedback /></Shell></ProtectedRoute>} />
          <Route path="/admin/opportunities" element={<ProtectedRoute allowedRoles={["admin"]}><Shell><AdminOpportunities /></Shell></ProtectedRoute>} />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        </CareerProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
