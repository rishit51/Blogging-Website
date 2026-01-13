import { Heading } from "../component/Heading";
import { Warning } from "../component/Warning";
import { Inputbox } from "../component/Inputbox";
import { Button } from "../component/Button";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Quotes } from "../component/Quotes";
import { Error as ErrorIcon } from "../Icons";
import { useAuth } from "../context/AuthContext"; // ← Add this import

const api_url = import.meta.env.VITE_BASE_URL;

export const signOut = () => {
  localStorage.removeItem("access_token");
  window.location.href = "/signin";
};

export const Signin = () => {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const { login } = useAuth(); // ← Move this to component top level

  const handleSignIn = async (e) => {
    if (e) e.preventDefault();
    setError("");

    try {
      const form = new URLSearchParams();
      form.append("username", email);
      form.append("password", password);

      const res = await fetch(`${api_url}/token`, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
        body: form.toString(),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Invalid email or password");
      }

      const data = await res.json();

      await login(data.access_token); // ← Fixed: use 'data' instead of 'body'
      navigate("/");
    } catch (err) {
      setError(err.message || "Unable to login. Please try again.");
    }
  };

  const handleInputChange = (setter) => (e) => {
    setError("");
    setter(e.target.value);
  };

  return (
    <div className="flex min-h-screen bg-gradient-to-br from-blue-100 to-white">
      <div className="w-full lg:w-1/2 p-4 lg:p-8 flex justify-center items-center bg-blend-luminosity">
        <div className="rounded-md shadow-xl w-full max-w-md bg-white p-6 lg:p-8">
          <form onSubmit={handleSignIn}>
            <Heading label={"Login"} />
            <Warning
              label={"Don't have an account?"}
              buttonText={"Sign up"}
              to={"/signup"}
            />

            <Inputbox
              label={"Email"}
              placeholder={"Enter your email"}
              onChange={handleInputChange(setEmail)}
              type={"email"}
            />
            <Inputbox
              label={"Password"}
              placeholder={"Enter your password"}
              onChange={handleInputChange(setPassword)}
              type={"password"}
            />

            {error && (
              <div
                className="flex items-center p-4 mb-4 text-sm text-red-800 border border-red-300 rounded-lg bg-red-50 dark:bg-gray-800 dark:text-red-400 dark:border-red-800"
                role="alert"
              >
                <ErrorIcon />
                <span className="sr-only">Error</span>
                <div>
                  <span className="font-medium">Error alert!</span> {error}
                </div>
              </div>
            )}

            <Button
              label={"Login"}
              onClick={handleSignIn}
              type="submit"
              className="mt-4"
            />
          </form>
        </div>
      </div>

      <div className="hidden lg:flex lg:w-1/2 bg-slate-50 justify-center items-center p-8">
        <Quotes />
      </div>
    </div>
  );
};