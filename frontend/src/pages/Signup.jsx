import { Heading } from "../component/Heading";
import { Warning } from "../component/Warning";
import { Inputbox } from "../component/Inputbox";
import { Button } from "../component/Button";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Quotes } from "../component/Quotes";

const api_url = import.meta.env.VITE_BASE_URL ;



export const Signup = () => {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const handleSignUp = async (e) => {

        if (e) e.preventDefault();
        setError("");
      
        try {
          const res = await fetch(`${api_url}/register/user`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
            },
            body: JSON.stringify({
              email,
              password,
              username: name,
            }),
          });
      
          if (!res.ok) {
            const errData = await res.json();
            throw new Error(errData.detail || "Signup failed");
          }
      
          const data = await res.json();
      
          navigate("/signin", { state: { username: data.user.username } });
        } catch (err) {
          setError(err.message || "Failed to sign up. Please try again.");
        }
    
  };

  const handleInputChange = (setter) => (
    e
  ) => {
    setError("");
    setter(e.target.value);
  };

  return (
    <div className="flex min-h-screen bg-gradient-to-br from-blue-100 to-white">
      <div className="w-full lg:w-1/2 p-4 lg:p-8 flex justify-center items-center bg-blend-luminosity">
        <div className="rounded-md shadow-xl w-full max-w-md bg-white p-6 lg:p-8">
          <form onSubmit={handleSignUp}>
            <Heading label={"Create an account"} />
            <Warning label={"Already have an account?"} buttonText={"Login"} to={"/signin"} />
            <Inputbox
              label={"Username"}
              placeholder={"Enter your name"}
              onChange={handleInputChange(setName)}
              type={"text"}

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
              label={"Sign up"}
              onClick={handleSignUp}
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