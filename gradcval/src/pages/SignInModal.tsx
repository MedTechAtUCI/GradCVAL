import { Button } from "medtech-ui";
import { useNavigate } from "react-router-dom";
import { useState } from "react";
import "./SignInModal.css"

interface SignInPopupProps {
    onClose: () => void;
}

export default function SignInModal({ onClose }: SignInPopupProps) {
    const navigate = useNavigate()
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");

    const handleSignIn = async () => {
        if (!email || !password) {
            setError("Please enter email or password");
            return;
        }
        navigate("/game")
    };

    return(
        <div className="sign-in-overlay" onClick={onClose}>
            <div className="popup-box" onClick={(e) => e.stopPropagation()}>
                <button className="close-button" onClick={onClose}>
                    X
                </button>

                <h1>Sign In</h1>

                <form onSubmit={(e) => e.preventDefault()}>
                    <input type="email" placeholder="Email" required onChange={(e) => setEmail(e.target.value)} />
                    <input type="password" placeholder="Password" required onChange={(e) => setPassword(e.target.value)} />
                    {error && <p>{error}</p>}
                    <Button variant="primary" type="submit" onClick={handleSignIn}>Sign In</Button>
                </form>
            </div>
        </div>
    );
}