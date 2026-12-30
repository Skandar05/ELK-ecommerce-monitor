import './KibanaDashboard.css'

function KibanaDashboard() {
  return (
    <main className="kibana-page">
      <iframe
        className="kibana-frame"
        src="http://localhost:5601/kibana/app/dashboards#/view/modern-executive-dashboard?embed=true&_g=()&hide-filter-bar=true"
        title="E-commerce Monitoring Dashboard"
      />
    </main>
  )
}
export default KibanaDashboard
