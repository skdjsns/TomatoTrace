import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";

import { apiRequest } from "../api";
import { saveSession, type SessionUser } from "../auth";

interface LoginResponse {
  access_token: string;
  user: SessionUser;
}

export function LoginPage() {
  const navigate = useNavigate();
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin123");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const response = await apiRequest<LoginResponse>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
      saveSession({ token: response.access_token, user: response.user });
      navigate("/admin");
    } catch (err) {
      setError(err instanceof Error ? err.message : "登录失败");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="login-shell">
      <section className="login-panel">
        <div className="brand-block">
          <span className="eyebrow">完全离线 · 可追溯</span>
          <h1>TomatoTrace / 棚知</h1>
          <p>温室番茄多源感知与 AI 决策溯源系统</p>
        </div>
        <form onSubmit={handleSubmit}>
          <label>
            用户名
            <input value={username} onChange={(event) => setUsername(event.target.value)} />
          </label>
          <label>
            密码
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>
          {error && <div className="form-error">{error}</div>}
          <button className="primary-button" disabled={submitting} type="submit">
            {submitting ? "正在验证…" : "进入系统"}
          </button>
        </form>
        <div className="login-hints">
          <span>管理员：admin / admin123</span>
          <span>观测员：observer / observer123</span>
        </div>
      </section>
    </main>
  );
}
