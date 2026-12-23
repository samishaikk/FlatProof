import { useNavigate } from "react-router";

import { api } from "../api";
import { useAuth } from "../auth-context";

export default function UserMenu() {
  const { user, setUser } = useAuth();
  const navigate = useNavigate();

  if (!user) return null;

  async function logout() {
    await api.logout();
    setUser(null);
    navigate("/login");
  }

  return (
    <div className="row">
      <span className="muted">{user.email}</span>
      <button type="button" className="secondary" onClick={() => void logout()}>
        Log out
      </button>
    </div>
  );
}