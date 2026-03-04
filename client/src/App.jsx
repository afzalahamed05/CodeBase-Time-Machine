import { useState, useCallback, useEffect, useRef } from "react";
import ReactFlow, {
  Background,
  Controls,
  useNodesState,
  useEdgesState,
  MarkerType,
} from "reactflow";
import dagre from "dagre";
import "reactflow/dist/style.css";
import "./App.css";

const nodeWidth = 220;
const nodeHeight = 60;

function layout(nodes, edges) {
  const g = new dagre.graphlib.Graph();
  g.setGraph({
    rankdir: "TB",
    nodesep: 95,
    ranksep: 165,
    edgesep: 50,
    ranker: "longest-path",
  });
  g.setDefaultEdgeLabel(() => ({}));

  nodes.forEach((node) => {
    g.setNode(node.id, { width: nodeWidth, height: nodeHeight });
  });

  edges.forEach((edge) => {
    g.setEdge(edge.source, edge.target);
  });

  dagre.layout(g);

  return nodes.map((node) => {
    const pos = g.node(node.id);
    return {
      ...node,
      position: {
        x: pos.x - nodeWidth / 2,
        y: pos.y - nodeHeight / 2,
      },
      sourcePosition: "bottom",
      targetPosition: "top",
    };
  });
}

export default function App() {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [selected, setSelected] = useState(null);
  const [detail, setDetail] = useState(null);
  const [explanation, setExplanation] = useState("");
  const [error, setError] = useState("");

  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);

  const reactFlowRef = useRef(null);

  const analyze = async () => {
    if (!url) return;

    setLoading(true);
    setError("");
    setNodes([]);
    setEdges([]);

    try {
      const res = await fetch("http://127.0.0.1:8000/analyze/github", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });

      if (!res.ok) throw new Error("Backend responded with error");

      const json = await res.json();

      const moduleColors = [
        "#6D28D9",
        "#7C3AED",
        "#8B5CF6",
        "#A78BFA",
        "#C084FC",
      ];

      const newNodes = json.graph.nodes.map((n) => ({
        id: n.id,
        data: { label: n.id.split("/").pop() },
        position: { x: 0, y: 0 },
        style: {
          background: `linear-gradient(135deg, ${
            moduleColors[n.module % moduleColors.length]
          }, #22D3EE20)`,
          border: "1px solid #8B5CF6",
          color: "white",
          borderRadius: 12,
          fontSize: 12,
          padding: "10px 14px",
          fontWeight: 600,
        },
      }));

      const newEdges = json.graph.edges.map((e) => ({
        id: `e-${e.source}→${e.target}`,
        source: e.source,
        target: e.target,
        animated: true,
        type: "smoothstep",
        style: {
          stroke: "url(#edgeGradient)",
          strokeWidth: 2.8,
        },
        markerEnd: {
          type: MarkerType.ArrowClosed,
          width: 20,
          height: 20,
          color: "#C084FC",
        },
      }));

      const layoutedNodes = layout(newNodes, newEdges);

      setNodes(layoutedNodes);
      setEdges(newEdges);

      // Small delay helps React Flow calculate viewport & edges correctly
      setTimeout(() => {
        reactFlowRef.current?.fitView({
          padding: 0.18,
          duration: 800,
          includeHiddenNodes: false,
        });
      }, 60);
    } catch (err) {
      console.error(err);
      setError("Backend not reachable or responded with error.");
    } finally {
      setLoading(false);
    }
  };

  const onNodeClick = useCallback(async (_, node) => {
    setSelected(node.id);
    setExplanation("Loading AI explanation...");
    setDetail(null);

    try {
      const detailRes = await fetch("http://127.0.0.1:8000/file-detail", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: node.id }),
      });

      const detailJson = await detailRes.json();
      setDetail(detailJson);

      const aiRes = await fetch("http://127.0.0.1:8000/ai-explain", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: node.id }),
      });

      const aiJson = await aiRes.json();
      setExplanation(aiJson.explanation);
    } catch {
      setExplanation("AI server error.");
    }
  }, []);

  return (
    <div className="app">
      <svg width="0" height="0">
        <defs>
          <linearGradient id="edgeGradient" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#A78BFA" />
            <stop offset="100%" stopColor="#22D3EE" />
          </linearGradient>
        </defs>
      </svg>

      <div className="topbar">
        <div className="title">
          Codebase <span>Time Machine</span>
        </div>

        <div className="input-wrapper">
          <input
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="Paste GitHub repository URL..."
            onKeyDown={(e) => e.key === "Enter" && analyze()}
          />
        </div>

        <button
          className="analyze-btn"
          onClick={analyze}
          disabled={loading}
        >
          {loading ? "Analyzing..." : "Analyze"}
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      <div className="workspace">
        <div className="graph">
          <ReactFlow
            ref={reactFlowRef}
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onNodeClick={onNodeClick}
            fitView
            minZoom={0.2}
            maxZoom={2}
          >
            <Background gap={22} size={1.2} color="#6D28D930" />
            <Controls />
          </ReactFlow>
        </div>

        <div className="panel">
          <div className="panel-header">
            {selected ? selected.split("/").pop() : "Select a Node"}
          </div>

          {selected && <div className="panel-path">{selected}</div>}

          {detail && (
            <div className="detail">
              <div>
                <span className="label">Language</span>
                <span className="value">{detail.language}</span>
              </div>

              {detail.imports?.length > 0 && (
                <div>
                  <span className="label">Imports</span>
                  <div className="tag-list">
                    {detail.imports.map((imp, i) => (
                      <span key={i} className="tag">
                        {imp}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {detail.functions?.length > 0 && (
                <div>
                  <span className="label">Functions</span>
                  <div className="tag-list">
                    {detail.functions.map((fn, i) => (
                      <span key={i} className="tag">
                        {fn}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {explanation && (
            <div className="explanation">{explanation}</div>
          )}
        </div>
      </div>
    </div>
  );
}