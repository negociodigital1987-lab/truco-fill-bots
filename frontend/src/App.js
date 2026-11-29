import { useEffect } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { SignIn, SignUp } from "@clerk/react";
import ClerkAuthProvider from "@/components/auth/ClerkAuthProvider";
import { Toaster } from "@/components/ui/sonner";
import Header from "@/components/Header";
import Lobby from "@/pages/Lobby";
import Game from "@/pages/Game";
import Wallet from "@/pages/Wallet";
import PaymentResult from "@/pages/PaymentResult";

const AuthPage = ({ children }) => (
  <div className="flex items-center justify-center py-16 px-4">{children}</div>
);

function App() {
  useEffect(() => { document.documentElement.classList.add("dark"); }, []);
  return (
    <div className="app-bg grain">
      <BrowserRouter>
        <ClerkAuthProvider>
          <div className="relative z-10">
            <Header />
            <Routes>
              <Route path="/" element={<Lobby />} />
              <Route path="/mesa/:matchId" element={<Game />} />
              <Route path="/carteira" element={<Wallet />} />
              <Route path="/payment/success" element={<PaymentResult success />} />
              <Route path="/payment/cancel" element={<PaymentResult />} />
              <Route path="/sign-in/*" element={<AuthPage><SignIn routing="path" path="/sign-in" signUpUrl="/sign-up" withSignUp /></AuthPage>} />
              <Route path="/sign-up/*" element={<AuthPage><SignUp routing="path" path="/sign-up" signInUrl="/sign-in" /></AuthPage>} />
            </Routes>
          </div>
          <Toaster richColors position="top-center" />
        </ClerkAuthProvider>
      </BrowserRouter>
    </div>
  );
}

export default App;
