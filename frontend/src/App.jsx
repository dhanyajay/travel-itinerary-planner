import React, { useState } from 'react';
import axios from 'axios';

export default function App() {
  const [form, setForm] = useState({ origin: 'Delhi', dest: 'Hyderabad', persona: 'Backpacker' });
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const handleSearch = async () => {
    setLoading(true);
    try {
      const res = await axios.get('http://localhost:8000/plan', { params: form });
      setResult(res.data);
    } catch (err) {
      alert("Backend error. Ensure FastAPI is running.");
    }
    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-gray-50 p-8 font-sans">
      <div className="max-w-5xl mx-auto bg-white rounded-xl shadow-lg p-8">
        <h1 className="text-3xl font-bold text-blue-700 mb-6">AI Trip Orchestrator</h1>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          <input className="border p-3 rounded" placeholder="Origin" value={form.origin} onChange={e => setForm({...form, origin: e.target.value})} />
          <input className="border p-3 rounded" placeholder="Destination" value={form.dest} onChange={e => setForm({...form, dest: e.target.value})} />
          <select className="border p-3 rounded" value={form.persona} onChange={e => setForm({...form, persona: e.target.value})}>
            <option>Backpacker</option>
            <option>Luxury</option>
            <option>Family-Friendly</option>
          </select>
        </div>

        <button onClick={handleSearch} disabled={loading} className="w-full bg-blue-600 text-white font-bold py-3 rounded-lg hover:bg-blue-700 transition">
          {loading ? "Analyzing Datasets..." : "Generate Itinerary"}
        </button>

        {result && (
          <div className="mt-10 grid grid-cols-1 md:grid-cols-2 gap-8">
            <section>
              <h2 className="text-xl font-bold border-b-2 border-blue-200 pb-2 mb-4">✈️ Best Flights</h2>
              {result.flights.map((f, i) => (
                <div key={i} className="bg-blue-50 p-3 rounded mb-2 flex justify-between">
                  <span>{f.airline}</span>
                  <span className="font-bold text-green-700">₹{f.price}</span>
                </div>
              ))}
            </section>

            <section>
              <h2 className="text-xl font-bold border-b-2 border-blue-200 pb-2 mb-4">🏨 Top Hotel Matches</h2>
              {result.hotels.map((h, i) => (
                <div key={i} className="bg-gray-50 p-3 rounded mb-2">
                  <div className="font-bold">{h['Hotel Name']}</div>
                  <div className="text-sm text-gray-600">{h['Location']} | ⭐ {h['Rating']}</div>
                </div>
              ))}
            </section>
          </div>
        )}
      </div>
    </div>
  );
}