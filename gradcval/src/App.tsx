import { Button } from "medtech-ui";

export default function App() {
  return (
    <>
      <Button onClick={() => alert("Saved!")}>Save</Button>
      <Button variant="secondary" size="sm">Cancel</Button>
      <Button disabled>Disabled</Button>
    </>
  );
}