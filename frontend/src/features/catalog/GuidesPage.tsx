import { Link } from "react-router";

export function GuidesPage() {
  return (
    <div className="page">
      <h1>Vietnamese Hair Buying Guide</h1>
      <p className="muted">
        Compare hair grades, drawn fullness, lace constructions, cap sizing, and stretched lengths before ordering for your salon or retail store.
      </p>

      <section className="callout">
        <h2>1. Vietnamese Hair Grades</h2>
        <div className="guide-grid">
          <div className="card">
            <h3>Raw Single Donor</h3>
            <p className="muted">100% unprocessed human hair from one donor. Aligned cuticles, high elasticity, lifts safely up to #613 blonde without shedding.</p>
          </div>
          <div className="card">
            <h3>Virgin Unprocessed</h3>
            <p className="muted">Clean donor-blended hair with intact cuticles. Ideal for natural #1B/#2 installs, silk presses, and reusable bone-straight wigs.</p>
          </div>
          <div className="card">
            <h3>Remy Steam Processed</h3>
            <p className="muted">Cuticle-aligned hair steam-textured into Water Wave, Deep Curly, or Body Wave patterns without harsh acid baths.</p>
          </div>
          <div className="card">
            <h3>Color &amp; Bleached (#613 / Piano)</h3>
            <p className="muted">Factory-colored blonde or highlight tones conditioned with protein treatments for immediate styling out of the box.</p>
          </div>
        </div>
      </section>

      <section className="callout">
        <h2>2. Single vs Double vs Super Double Drawn</h2>
        <div className="table-scroll">
          <table className="page-table">
            <thead>
              <tr><th>Fullness</th><th>Ratio of Full-Length Strands</th><th>Best For</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Single Drawn</strong></td>
                <td>~50–60% full length, natural taper at tips</td>
                <td>Budget everyday installs &amp; natural layered looks</td>
              </tr>
              <tr>
                <td><strong>Double Drawn</strong></td>
                <td>~75–80% equal length from root to ends</td>
                <td>Thick bobs, bone straight bundles, bouncy body wave</td>
              </tr>
              <tr>
                <td><strong>Super Double Drawn</strong></td>
                <td>85%+ ultra-thick uniform strands root to tip</td>
                <td>Luxury bone-straight wigs, maximum volume with 2–3 bundles</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="callout">
        <h2>3. Lace Types &amp; Cap Size Reference</h2>
        <div className="guide-grid">
          <div className="card">
            <h3>HD Lace vs Transparent vs Swiss</h3>
            <ul>
              <li><strong>HD Lace:</strong> Ultra-thin film that melts invisibly across all skin tones; best for studio/bridal finishes.</li>
              <li><strong>Transparent Lace:</strong> Durable, sheer light-toned mesh easy to tint for dark-to-medium complexions.</li>
              <li><strong>Swiss Lace:</strong> Reinforced everyday daily-wear lace with comfortable breathability.</li>
            </ul>
          </div>
          <div className="card">
            <h3>Standard Cap Sizing</h3>
            <ul>
              <li><strong>Small:</strong> 21.0" – 21.5" circumference</li>
              <li><strong>Medium (Standard):</strong> 22.0" – 22.5" circumference</li>
              <li><strong>Large:</strong> 23.0" – 23.5" circumference</li>
              <li><strong>Adjustable / Glueless:</strong> Elastic band + combs for strap-free daily wear</li>
            </ul>
          </div>
        </div>
      </section>

      <section className="callout">
        <h2>4. Hair Length Guide (Measured Stretched)</h2>
        <p className="muted">Curly and deep wave textures shrink 2"–4" visually. Order one length longer for wavy/curly finishes.</p>
        <div className="table-scroll">
          <table className="page-table">
            <thead>
              <tr><th>Inches</th><th>Centimeters</th><th>Visual Fall (Straight)</th><th>Visual Fall (Curly)</th></tr>
            </thead>
            <tbody>
              <tr><td>12" – 14"</td><td>30 – 35 cm</td><td>Chin to Collarbone (Bob)</td><td>Jawline</td></tr>
              <tr><td>16" – 18"</td><td>40 – 45 cm</td><td>Below Shoulders</td><td>Collarbone</td></tr>
              <tr><td>20" – 22"</td><td>50 – 55 cm</td><td>Mid-Back</td><td>Bra Strap</td></tr>
              <tr><td>24" – 28"</td><td>60 – 70 cm</td><td>Lower-Back to Waist</td><td>Mid-Back</td></tr>
              <tr><td>30" – 32"</td><td>75 – 80 cm</td><td>Hip Length</td><td>Waist</td></tr>
            </tbody>
          </table>
        </div>
        <div style={{ marginTop: "1.25rem" }}>
          <Link className="button-link" to="/products">Explore All Products →</Link>
        </div>
      </section>
    </div>
  );
}
