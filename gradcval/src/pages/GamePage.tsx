import { useNavigate } from "react-router-dom";
import { useState } from "react"
import { Button } from "medtech-ui"

export default function GamePage() {
  const navigate = useNavigate();
  const [answers, setAnswers] = useState()
  return (
    <main>
      <h1>Game</h1>
      <Button onClick={() => navigate("/")}>Back to title</Button>
    </main>
  );
}