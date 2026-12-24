import { Link } from "react-router";

const STEPS = [
  {
    title: "Record the move-in",
    text: "Add each room with its condition, notes and photos, straight from your phone camera, on the day you get the keys.",
  },
  {
    title: "Both of you sign",
    text: "Your landlord gets a private link by email to check every room and sign. After that the report is locked.",
  },
  {
    title: "Settle at move-out",
    text: "Record the move-out the same way. FlatProof shows which rooms got worse, and every deduction needs a photo as evidence.",
  },
];

const FEATURES = [
  {
    title: "Photos you can check",
    text: "Each photo gets a SHA-256 fingerprint when you upload it. If a file is swapped later, the check shows it.",
  },
  {
    title: "Locked once signed",
    text: "The signed report gets its own fingerprint, so nobody can quietly change the notes afterwards.",
  },
  {
    title: "Private landlord link",
    text: "Only your landlord's email gets the signing link, and it expires after 14 days.",
  },
  {
    title: "Fair deductions",
    text: "Your landlord can only charge for rooms that got worse, and you accept or dispute each charge.",
  },
  {
    title: "Refund worked out",
    text: "FlatProof adds up the accepted deductions and shows what you should get back from your deposit.",
  },
  {
    title: "PDF copy",
    text: "Both of you can download the signed report as a PDF to keep.",
  },
];

function ExampleReport() {
  const rooms = [
    { name: "Hall", condition: "good", note: "" },
    { name: "Kitchen", condition: "fair", note: "Tap is loose" },
    { name: "Bedroom 1", condition: "damaged", note: "Stain on the wall near the window" },
  ];

  return (
    <div className="card stack example" aria-label="Example report">
      <div className="row">
        <strong>Move-in report</strong>
        <span className="badge signed">signed</span>
        <span className="muted">Example</span>
      </div>
      <div>
        {rooms.map((room) => (
          <div key={room.name} className="example-room">
            <div>
              <strong>{room.name}</strong>
              {room.note && <p className="muted">{room.note}</p>}
            </div>
            <span className={`condition ${room.condition}`}>{room.condition}</span>
          </div>
        ))}
      </div>
      <p className="muted">
        Fingerprint: <code className="hash">9f2c41e07b…</code>
      </p>
    </div>
  );
}

export default function HomePage() {
  return (
    <div className="stack">
      <section className="hero">
        <div className="stack">
          <p className="eyebrow">For tenants</p>
          <h1>Get your security deposit back, with proof.</h1>
          <p className="lead">
            Record your flat room by room on the day you move in, and get your landlord to sign it. When you move out,
            FlatProof compares the two reports, so every deduction needs evidence.
          </p>
          <div className="row">
            <Link className="button" to="/signup">
              Get started
            </Link>
            <Link className="button secondary" to="/login">
              Log in
            </Link>
          </div>
        </div>
        <ExampleReport />
      </section>

      <section className="section">
        <h2>How it works</h2>
        <div className="grid-3">
          {STEPS.map((step, index) => (
            <div key={step.title} className="card stack">
              <span className="step-number">{index + 1}</span>
              <h3>{step.title}</h3>
              <p className="muted">{step.text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="section">
        <h2>Why it holds up</h2>
        <div className="grid-3">
          {FEATURES.map((feature) => (
            <div key={feature.title} className="card stack">
              <h3>{feature.title}</h3>
              <p className="muted">{feature.text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="cta">
        <h2>Moving into a new flat soon?</h2>
        <p>Start the move-in report on the day you get the keys.</p>
        <Link className="button" to="/signup">
          Create your account
        </Link>
      </section>
    </div>
  );
}