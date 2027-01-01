import { Button } from "medtech-ui"
import "./TitlePage.css"
import { useState } from "react";
import SignInModal from "./SignInModal";

export default function TitlePage() {
  const [showLogin, setShowLogin] = useState(false);
  const [show, setShow] = useState(true)

  return (
    <div className="title-page">
      <img src="/GradCVAL Assets/GradCVAL - Title.png" alt="GRADCVAL" className="title-image" />
      <div className="startButton">
        <Button variant = "primary" onClick={() => {setShowLogin(true); setShow(false)}}>Start</Button>
      </div>
      {showLogin && (
        <SignInModal onClose={() => setShowLogin(false)} />
      )}
      <img src="/GradCVAL Assets/GradCVAL - Characters.png" alt="animals" className="characters-image" />
      <img src="/GradCVAL Assets/Top Grass.png" alt="grass" className="top-grass" />
    </div>
  );
}