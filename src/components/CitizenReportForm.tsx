import { useState } from "react";
import { X, AlertTriangle, MapPin, CheckCircle, Plus } from "lucide-react";

export function CitizenReportForm() {
  const [isOpen, setIsOpen] = useState(false);
  const [status, setStatus] = useState<"IDLE" | "SUBMITTING" | "SUCCESS" | "ERROR">("IDLE");
  
  const [formData, setFormData] = useState({
    reportType: "ACCIDENT_REPORT",
    description: "",
    severity: "MEDIUM",
    latitude: 21.1458,
    longitude: 79.0882,
    locationName: "Nagpur, India"
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatus("SUBMITTING");
    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL}/citizen-reports`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(formData)
      });
      if (response.ok) {
        setStatus("SUCCESS");
        setTimeout(() => {
          setIsOpen(false);
          setStatus("IDLE");
          setFormData({ ...formData, description: "" });
        }, 3000);
      } else {
        setStatus("ERROR");
      }
    } catch {
      setStatus("ERROR");
    }
  };

  const getUserLocation = () => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition((position) => {
        setFormData({
          ...formData,
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          locationName: "Current Location"
        });
      });
    }
  };

  return (
    <>
      <button 
        onClick={() => setIsOpen(true)}
        className="fixed bottom-6 right-6 bg-blue-600 text-white rounded-full p-4 shadow-lg hover:bg-blue-500 transition-colors z-50 flex items-center justify-center gap-2 font-medium"
      >
        <Plus size={20} />
        Report Issue
      </button>

      {isOpen && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-xl w-full max-w-md overflow-hidden shadow-2xl flex flex-col">
            <div className="flex items-center justify-between p-4 border-b border-slate-800 bg-slate-900/50">
              <h2 className="text-lg font-semibold flex items-center gap-2">
                <AlertTriangle size={18} className="text-blue-400" />
                Report City Issue
              </h2>
              <button onClick={() => setIsOpen(false)} className="text-slate-400 hover:text-white transition-colors">
                <X size={20} />
              </button>
            </div>
            
            {status === "SUCCESS" ? (
              <div className="p-8 flex flex-col items-center justify-center text-center gap-4">
                <div className="w-16 h-16 bg-green-500/20 text-green-400 rounded-full flex items-center justify-center">
                  <CheckCircle size={32} />
                </div>
                <div>
                  <h3 className="text-xl font-medium text-white mb-2">Report Submitted</h3>
                  <p className="text-slate-400">Thank you for reporting this issue. City services have been notified.</p>
                </div>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="p-4 flex flex-col gap-4">
                <div className="flex flex-col gap-1.5">
                  <label className="text-sm font-medium text-slate-300">Issue Type</label>
                  <select 
                    value={formData.reportType}
                    onChange={(e) => setFormData({...formData, reportType: e.target.value})}
                    className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-blue-500"
                  >
                    <option value="ACCIDENT_REPORT">Road Accident</option>
                    <option value="TRAFFIC_ISSUE">Traffic Issue</option>
                    <option value="ROAD_DAMAGE">Road Damage</option>
                    <option value="FLOODING_REPORT">Flooding</option>
                    <option value="POWER_OUTAGE_REPORT">Power Outage</option>
                    <option value="WATER_LEAKAGE">Water Leakage</option>
                    <option value="PUBLIC_TRANSPORT_ISSUE">Public Transport</option>
                    <option value="OTHER_ISSUE">Other</option>
                  </select>
                </div>
                
                <div className="flex flex-col gap-1.5">
                  <label className="text-sm font-medium text-slate-300">Severity</label>
                  <div className="flex rounded-lg overflow-hidden border border-slate-800">
                    {(["LOW", "MEDIUM", "HIGH", "CRITICAL"] as const).map(sev => (
                      <button
                        key={sev}
                        type="button"
                        onClick={() => setFormData({...formData, severity: sev})}
                        className={`flex-1 py-2 text-xs font-medium transition-colors ${formData.severity === sev ? "bg-slate-700 text-white" : "bg-slate-950 text-slate-400 hover:bg-slate-900"}`}
                      >
                        {sev}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="flex flex-col gap-1.5">
                  <div className="flex items-center justify-between">
                    <label className="text-sm font-medium text-slate-300">Location</label>
                    <button type="button" onClick={getUserLocation} className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1">
                      <MapPin size={12} /> Use My Location
                    </button>
                  </div>
                  <input 
                    type="text" 
                    value={formData.locationName}
                    onChange={(e) => setFormData({...formData, locationName: e.target.value})}
                    placeholder="E.g., 123 Main St" 
                    className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-blue-500"
                  />
                </div>

                <div className="flex flex-col gap-1.5">
                  <label className="text-sm font-medium text-slate-300">Description</label>
                  <textarea 
                    value={formData.description}
                    onChange={(e) => setFormData({...formData, description: e.target.value})}
                    placeholder="Provide details about the issue..." 
                    className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-blue-500 min-h-[100px] resize-none"
                    required
                  />
                </div>
                
                {status === "ERROR" && (
                  <div className="text-red-400 text-sm bg-red-400/10 border border-red-400/20 p-2 rounded">
                    Failed to submit report. Please try again later.
                  </div>
                )}
                
                <div className="pt-2 flex gap-3">
                  <button 
                    type="button" 
                    onClick={() => setIsOpen(false)}
                    className="flex-1 py-2 rounded-lg border border-slate-700 text-slate-300 font-medium text-sm hover:bg-slate-800 transition-colors"
                  >
                    Cancel
                  </button>
                  <button 
                    type="submit" 
                    disabled={status === "SUBMITTING"}
                    className="flex-1 py-2 rounded-lg bg-blue-600 text-white font-medium text-sm hover:bg-blue-500 transition-colors disabled:opacity-50"
                  >
                    {status === "SUBMITTING" ? "Submitting..." : "Submit Report"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </>
  );
}
