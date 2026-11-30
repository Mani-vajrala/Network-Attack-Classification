import { Database, FlaskConical, Network, Shield, Cpu } from 'lucide-react'
import { Card } from '../components/common/Card'

export function About() {
  return (
    <div className="space-y-6">
      <div>
        <p className="page-eyebrow">Project Information</p>
        <h1 className="page-title mt-1">About this system</h1>
      </div>
      <Card className="p-6">
        <div className="flex items-start gap-4">
          <div className="grid h-12 w-12 shrink-0 place-items-center rounded-xl border border-electric/20 bg-electric/10 text-electric"><Network size={23} /></div>
          <div>
            <h2 className="text-lg font-semibold text-slate-100">Network Intrusion Detection and Attack Classification</h2>
            <p className="mt-2 max-w-3xl text-sm leading-7 text-slate-400">
              This application provides a supervised machine-learning interface for classifying submitted CICIDS2017 network-flow features. It analyzes feature data sent through the API and does not capture or monitor live packets.
            </p>
          </div>
        </div>
      </Card>
      <div className="grid gap-4 md:grid-cols-2">
        {[
          { icon: Database, title: 'CICIDS2017 dataset', text: 'A controlled intrusion-detection dataset containing benign traffic and multiple attack categories.' },
          { icon: FlaskConical, title: 'Supervised learning', text: 'The tuned Random Forest model performs 15-class classification from transformed flow features.' },
          { icon: Shield, title: '15 traffic classes', text: 'BENIGN plus fourteen attack classes, including DDoS, PortScan, brute-force, SSH, FTP, infiltration, bot, and web attacks.' },
          { icon: Cpu, title: 'Technology stack', text: 'Python, scikit-learn, FastAPI, React, TypeScript, Tailwind CSS, Recharts, and Vite.' },
        ].map((item) => (
          <Card key={item.title} className="p-5">
            <item.icon size={20} className="text-electric" />
            <h3 className="mt-4 font-semibold text-slate-100">{item.title}</h3>
            <p className="mt-2 text-sm leading-6 text-slate-400">{item.text}</p>
          </Card>
        ))}
      </div>
      <Card className="border-amber-500/20 bg-amber-500/5 p-5">
        <p className="text-sm leading-6 text-amber-200/80">
          Model confidence reflects this classifier's output for the supplied flow features. It is not a guarantee of real-world security or that submitted traffic is objectively benign or malicious.
        </p>
      </Card>
    </div>
  )
}
