import { Button } from "medtech-ui"
import "./TitlePage.css"
import { useState } from "react";
import SignInModal from "./SignInModal";

export default function TitlePage() {
  const [showLogin, setShowLogin] = useState(false);
  const [show, setShow] = useState(true)

  return (
    <div className="title-page">
      <div className="startButton">
        <Button variant = "primary" onClick={() => {setShowLogin(true); setShow(false)}}>Start</Button>
      </div>
      {showLogin && (
        <SignInModal onClose={() => setShowLogin(false)} />
      )}
    </div>
  );
}