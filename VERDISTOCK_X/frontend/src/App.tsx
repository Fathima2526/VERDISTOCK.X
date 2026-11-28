
import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import {
  Activity, AlertTriangle, Bot, Boxes, BrainCircuit, CheckCircle2,
  ChevronRight, ClipboardCheck, Database, GitBranch, LayoutDashboard,
  Package, Play, RefreshCw, Trash2, Plus, Pencil, X
} from 'lucide-react'

const API = 'http://127.0.0.1:8000/api'

type AnyObj = Record<string, any>

type ProductForm = {
  sku: string
  name: string
  category: string
  stock: number
  reorder_point: number
  unit_cost: number
  daily_demand: number
  expiry_date: string
}

const emptyProduct: ProductForm = {
  sku: '',
  name: '',
  category: 'General',
  stock: 0,
  reorder_point: 10,
  unit_cost: 0,
  daily_demand: 1,
  expiry_date: '',
}

const activeAgents = [
  'Central Orchestrator',
  'Demand Intelligence Agent',
  'Risk Detection Agent',
  'Supplier Intelligence Agent',
  'Inventory Optimization Agent',
  'Autonomous Execution Agent',
  'Verification & Learning Agent',
]

const agentDescriptions = [
  'Plans and delegates mission tasks',
  'Estimates demand and stock coverage',
  'Identifies inventory and operational risks',
  'Evaluates available supplier alternatives',
  'Calculates replenishment quantities',
  'Prepares approval-gated actions',
  'Verifies outcomes and records activity',
]

const nav = [
  ['Command Center', LayoutDashboard],
  ['Agent Observatory', BrainCircuit],
  ['Missions', GitBranch],
  ['Risk Intelligence', AlertTriangle],
  ['Approvals', ClipboardCheck],
  ['Inventory', Boxes],
  ['System', Database],
] as const

async function apiRequest(path: string, options: RequestInit = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...options.headers,
    },
  })

  const text = await response.text()
  let data: AnyObj = {}

  try {
    data = text ? JSON.parse(text) : {}
  } catch {
    data = { detail: text }
  }

  if (!response.ok) {
    throw new Error(data.detail || data.message || `Request failed (${response.status})`)
  }

  return data
}

export default function App() {
  const [page, setPage] = useState('Command Center')

  const [overview, setOverview] = useState<AnyObj>({})
  const [products, setProducts] = useState<AnyObj[]>([])
  const [suppliers, setSuppliers] = useState<AnyObj[]>([])
  const [missions, setMissions] = useState<AnyObj[]>([])
  const [approvals, setApprovals] = useState<AnyObj[]>([])
  const [activities, setActivities] = useState<AnyObj[]>([])
  const [agents, setAgents] = useState<AnyObj[]>([])

  // UPDATED: Risks are stored as a flat array from /api/risks
  const [risks, setRisks] = useState<AnyObj[]>([])

  const [system, setSystem] = useState<AnyObj>({})

  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [notice, setNotice] = useState('')
  const [noticeError, setNoticeError] = useState(false)

  const [selectedMission, setSelectedMission] = useState<number | null>(null)
  const [missionDetail, setMissionDetail] = useState<AnyObj | null>(null)

  const [showProductForm, setShowProductForm] = useState(false)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [productForm, setProductForm] = useState<ProductForm>(emptyProduct)
  const [savingProduct, setSavingProduct] = useState(false)

  const critical = products.filter(p => p.stock <= p.reorder_point)

  const pendingApprovals = approvals.filter(a => a.status === 'pending')

  const selectedActivities = selectedMission
    ? activities.filter(a => a.mission_id === selectedMission)
    : activities

  function showMessage(message: string, isError = false) {
    setNotice(message)
    setNoticeError(isError)
  }

  async function load(showLoader = false) {
    if (showLoader) setLoading(true)

    try {
      const [
        o, p, s, m, a, act, agentData, riskData, systemData
      ] = await Promise.all([
        apiRequest('/dashboard/overview'),
        apiRequest('/products'),
        apiRequest('/suppliers'),
        apiRequest('/missions'),
        apiRequest('/approvals'),
        apiRequest('/agent-activity'),
        apiRequest('/agents'),
        apiRequest('/risks'),
        apiRequest('/system/status'),
      ])

      setOverview(o)
      setProducts(Array.isArray(p) ? p : [])
      setSuppliers(Array.isArray(s) ? s : [])
      setMissions(Array.isArray(m) ? m : [])
      setApprovals(Array.isArray(a) ? a : [])
      setActivities(Array.isArray(act) ? act : [])
      setAgents(Array.isArray(agentData) ? agentData : [])

      // UPDATED: Correctly store the flat risk API response
      setRisks(Array.isArray(riskData) ? riskData : [])

      setSystem(systemData)
    } catch (error: any) {
      showMessage(
        error.message || 'Could not connect to the backend.',
        true
      )
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load(true)

    const timer = window.setInterval(() => {
      load()
    }, 6000)

    return () => window.clearInterval(timer)
  }, [])

  // -------------------------------------------------------
  // MISSION EXECUTION
  // -------------------------------------------------------

  async function runMission() {
    setBusy(true)
    showMessage('Starting supplier crisis analysis...')

    try {
      const data = await apiRequest('/missions/supplier-crisis', {
        method: 'POST',
      })

      setSelectedMission(data.mission.id)
      setMissionDetail(null)
      setPage('Agent Observatory')

      showMessage(
        'Supplier Crisis mission completed its analysis. Review the approval before execution.'
      )

      await load()
    } catch (error: any) {
      showMessage(error.message || 'Could not start the mission.', true)
    } finally {
      setBusy(false)
    }
  }

  async function openMission(id: number) {
    setSelectedMission(id)
    setPage('Missions')

    try {
      const data = await apiRequest(`/missions/${id}`)
      setMissionDetail(data)
    } catch (error: any) {
      showMessage(error.message || 'Could not load mission details.', true)
    }
  }

  // -------------------------------------------------------
  // APPROVAL ACTIONS
  // -------------------------------------------------------

  async function approvalAction(
    id: number,
    action: 'approve' | 'reject'
  ) {
    const confirmed = window.confirm(
      action === 'approve'
        ? 'Approve this replenishment proposal and update the local inventory records?'
        : 'Reject this proposal? No inventory changes will be made.'
    )

    if (!confirmed) return

    setBusy(true)

    try {
      const data = await apiRequest(`/approvals/${id}/${action}`, {
        method: 'POST',
      })

      showMessage(data.message || `Approval ${action} successful.`)
      await load()
    } catch (error: any) {
      showMessage(error.message || `Could not ${action} approval.`, true)
    } finally {
      setBusy(false)
    }
  }

  // -------------------------------------------------------
  // INVENTORY ACTIONS
  // -------------------------------------------------------

  function startAddProduct() {
    setEditingId(null)
    setProductForm(emptyProduct)
    setShowProductForm(true)
  }

  function startEditProduct(product: AnyObj) {
    setEditingId(product.id)

    setProductForm({
      sku: product.sku,
      name: product.name,
      category: product.category,
      stock: product.stock,
      reorder_point: product.reorder_point,
      unit_cost: product.unit_cost,
      daily_demand: product.daily_demand,
      expiry_date: product.expiry_date || '',
    })

    setShowProductForm(true)
  }

  async function saveProduct(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSavingProduct(true)

    const payload = {
      ...productForm,
      stock: Number(productForm.stock),
      reorder_point: Number(productForm.reorder_point),
      unit_cost: Number(productForm.unit_cost),
      daily_demand: Number(productForm.daily_demand),
      expiry_date: productForm.expiry_date || null,
    }

    try {
      if (editingId) {
        await apiRequest(`/products/${editingId}`, {
          method: 'PUT',
          body: JSON.stringify(payload),
        })

        showMessage('Product updated successfully.')
      } else {
        await apiRequest('/products', {
          method: 'POST',
          body: JSON.stringify(payload),
        })

        showMessage('New product added successfully.')
      }

      setShowProductForm(false)
      setEditingId(null)
      setProductForm(emptyProduct)

      await load()
    } catch (error: any) {
      showMessage(error.message || 'Could not save product.', true)
    } finally {
      setSavingProduct(false)
    }
  }

  async function deleteProduct(product: AnyObj) {
    if (!window.confirm(`Delete ${product.name}? This cannot be undone.`)) {
      return
    }

    try {
      await apiRequest(`/products/${product.id}`, {
        method: 'DELETE',
      })

      showMessage(`${product.name} deleted successfully.`)
      await load()
    } catch (error: any) {
      showMessage(error.message || 'Could not delete product.', true)
    }
  }

  // -------------------------------------------------------
  // RISK DATA - UPDATED
  // -------------------------------------------------------

  const allRisks = risks

  const lowStockRisks = risks.filter(risk =>
    risk.risk_type === 'low_stock' ||
    (
      Array.isArray(risk.reasons) &&
      risk.reasons.some((reason: string) =>
        reason.toLowerCase().includes('below reorder point')
      )
    )
  )

  const expiringRisks = risks.filter(risk =>
    risk.risk_type === 'expiring'
  )

  const expiredRisks = risks.filter(risk =>
    risk.risk_type === 'expired'
  )

  const overstockRisks = risks.filter(risk =>
    risk.risk_type === 'overstock'
  )

  // -------------------------------------------------------
  // UI
  // -------------------------------------------------------

  return (
    <div className="shell">

      {/* SIDEBAR */}

      <aside className="sidebar">
        <div className="brand">
          <div className="brandmark">
            <BrainCircuit size={22} />
          </div>

          <div>
            <b>VERDISTOCK <em>X</em></b>
            <small>INTELLIGENCE SYSTEM</small>
          </div>
        </div>

        <div className="workspace">
          <span className="live-dot" />
          LOCAL COMMAND CENTER
          <span className="chev">⌄</span>
        </div>

        <div className="navlabel">WORKSPACE</div>

        {nav.map(([name, Icon]) => (
          <button
            key={name}
            className={`navitem ${page === name ? 'selected' : ''}`}
            onClick={() => setPage(name)}
          >
            <Icon size={17} />
            {name}

            {name === 'Approvals' && pendingApprovals.length > 0 && (
              <span className="count">{pendingApprovals.length}</span>
            )}
          </button>
        ))}

        <div className="sidebarbottom">
          <div className="systemcard">
            <span className="live-dot" />
            SYSTEM {system.backend === 'online' ? 'ONLINE' : 'CHECKING'}
            <small>{system.database || 'Checking database...'}</small>
          </div>

          <small className="version">VERDISTOCK X · v2.0</small>
        </div>
      </aside>

      {/* MAIN CONTENT */}

      <main className="main">

        <header className="topbar">
          <div>
            <span className="crumb">WORKSPACE / </span>
            <b>{page}</b>
          </div>

          <div className="topright">
            <span className="pill">
              <span className="live-dot" />
              {system.backend === 'online' ? 'API CONNECTED' : 'CHECKING API'}
            </span>

            <button
              className="iconbtn"
              onClick={() => load(true)}
              title="Refresh data"
            >
              <RefreshCw size={16} />
            </button>

            <div className="avatar">FF</div>
          </div>
        </header>

        <div className="content">

          {/* PAGE HEADING */}

          <div className="pagehead">
            <div>
              <div className="eyebrow">
                AUTONOMOUS INVENTORY INTELLIGENCE
              </div>

              <h1>{page}</h1>

              <p>
                {page === 'Command Center'
                  ? 'A live operational view of your inventory intelligence network.'
                  : page === 'Agent Observatory'
                  ? 'Observe specialist agents, their decisions, and execution evidence.'
                  : page === 'Missions'
                  ? 'Create, monitor, and inspect inventory intelligence missions.'
                  : page === 'Risk Intelligence'
                  ? 'Monitor stock, expiry, and overstock risks.'
                  : page === 'Approvals'
                  ? 'Review and authorize agent-proposed inventory actions.'
                  : page === 'Inventory'
                  ? 'Manage products and monitor stock levels.'
                  : 'Monitor backend, database, and system activity.'}
              </p>
            </div>

            {page === 'Command Center' && (
              <button
                className="primary"
                onClick={runMission}
                disabled={busy}
              >
                <Play size={16} />
                {busy ? 'Running mission...' : 'Run Supplier Crisis Mission'}
              </button>
            )}
          </div>

          {/* NOTIFICATION */}

          {notice && (
            <div
              className="notice"
              style={{
                borderColor: noticeError ? '#ef7777' : undefined,
              }}
            >
              <Activity size={16} />

              {notice}

              <button onClick={() => setNotice('')}>×</button>
            </div>
          )}

          {loading && (
            <p className="muted">Loading data from VERDISTOCK X backend...</p>
          )}

          {/* ------------------------------------------------
              COMMAND CENTER
          ------------------------------------------------ */}

          {page === 'Command Center' && (
            <>
              <div className="statgrid">
                <Stat
                  label="MONITORED PRODUCTS"
                  value={overview.total_products ?? '—'}
                  icon={<Package />}
                  note="Products in local database"
                />

                <Stat
                  label="CRITICAL PRODUCTS"
                  value={overview.critical_products ?? '—'}
                  icon={<AlertTriangle />}
                  note="At or below reorder point"
                  tone="warn"
                />

                <Stat
                  label="ACTIVE MISSIONS"
                  value={overview.active_missions ?? '—'}
                  icon={<GitBranch />}
                  note="Running or awaiting approval"
                />

                <Stat
                  label="PENDING APPROVALS"
                  value={overview.pending_approvals ?? '—'}
                  icon={<ClipboardCheck />}
                  note="Human authorization required"
                  tone="violet"
                />
              </div>

              <div className="grid2">
                <section className="panel">
                  <PanelTitle title="Inventory health" tag="LIVE DATABASE" />

                  <div className="health">
                    <div
                      className="ring"
                      style={{
                        background: `conic-gradient(#30d6b0 ${(overview.inventory_health || 0) * 3.6}deg,#22283b 0)`,
                      }}
                    >
                      <div>
                        <b>{overview.inventory_health ?? 0}%</b>
                        <small>HEALTHY</small>
                      </div>
                    </div>

                    <div className="healthtext">
                      <b>{critical.length} products need attention</b>

                      <p>
                        Inventory health is calculated from product reorder
                        thresholds and expired inventory.
                      </p>

                      <span className="miniok">
                        <CheckCircle2 size={14} />
                        Database metrics loaded
                      </span>
                    </div>
                  </div>
                </section>

                <section className="panel">
                  <PanelTitle title="Agent network" tag="7 SPECIALISTS" />

                  <div className="agentmini">
                    {activeAgents.map(agent => {
                      const current = agents.find(a => a.name === agent)

                      return (
                        <div className="agentrow" key={agent}>
                          <span className="agenticon">
                            <Bot size={16} />
                          </span>

                          <span>{agent}</span>

                          <span className="status">
                            {(current?.status || 'IDLE').toUpperCase()}
                          </span>
                        </div>
                      )
                    })}
                  </div>
                </section>
              </div>

              <div className="grid2">
                <section className="panel">
                  <PanelTitle
                    title="Critical inventory watch"
                    tag={`${critical.length} ALERTS`}
                  />

                  {critical.length ? (
                    critical.map(product => (
                      <div className="productrow" key={product.id}>
                        <div>
                          <b>{product.name}</b>
                          <small>
                            {product.sku} · {product.category}
                          </small>
                        </div>

                        <div className="stock">
                          <b>{product.stock}</b>
                          <small>REORDER {product.reorder_point}</small>
                        </div>

                        <span className="risk">LOW STOCK</span>
                      </div>
                    ))
                  ) : (
                    <p className="muted">
                      No products currently below reorder point.
                    </p>
                  )}
                </section>

                <section className="panel">
                  <PanelTitle title="Recent missions" tag="HISTORY" />

                  {missions.length ? (
                    missions.slice(0, 4).map(mission => (
                      <div
                        className="missionrow"
                        key={mission.id}
                        onClick={() => openMission(mission.id)}
                        style={{ cursor: 'pointer' }}
                      >
                        <span className="missiondot" />

                        <div>
                          <b>{mission.title}</b>
                          <small>
                            {mission.status.replace('_', ' ').toUpperCase()}
                          </small>
                        </div>

                        <ChevronRight size={15} />
                      </div>
                    ))
                  ) : (
                    <p className="muted">
                      No missions yet. Run the supplier crisis mission to begin.
                    </p>
                  )}
                </section>
              </div>
            </>
          )}

          {/* ------------------------------------------------
              AGENT OBSERVATORY
          ------------------------------------------------ */}

          {page === 'Agent Observatory' && (
            <>
              <section className="panel">
                <PanelTitle
                  title="Multi-agent execution network"
                  tag="SPECIALIST WORKFLOW"
                />

                <div className="flow">
                  {activeAgents.map((agent, index) => {
                    const current = agents.find(a => a.name === agent)

                    return (
                      <div className="flowitem" key={agent}>
                        <div className="flowcircle">{index + 1}</div>

                        <div>
                          <b>{agent}</b>
                          <small>{agentDescriptions[index]}</small>

                          {current?.last_message && (
                            <small>{current.last_message}</small>
                          )}
                        </div>

                        <span className="status">
                          {(current?.status || 'IDLE').toUpperCase()}
                        </span>
                      </div>
                    )
                  })}
                </div>
              </section>

              <section className="panel">
                <PanelTitle
                  title="Agent execution evidence"
                  tag="DATABASE EVENTS"
                />

                {selectedActivities.length ? (
                  selectedActivities.map(activity => (
                    <div className="event" key={activity.id}>
                      <span className="eventline" />

                      <div>
                        <b>{activity.agent}</b>
                        <p>{activity.message}</p>
                        <small>
                          {new Date(activity.created_at).toLocaleString()}
                        </small>
                      </div>

                      <span className="done">
                        {activity.status.toUpperCase()}
                      </span>
                    </div>
                  ))
                ) : (
                  <p className="muted">
                    Run the Supplier Crisis mission to see agent activity.
                  </p>
                )}
              </section>
            </>
          )}

          {/* ------------------------------------------------
              MISSIONS
          ------------------------------------------------ */}

          {page === 'Missions' && (
            <>
              <section className="panel">
                <PanelTitle
                  title="Mission history"
                  tag={`${missions.length} MISSIONS`}
                />

                {missions.length ? (
                  missions.map(mission => (
                    <div
                      className="productrow"
                      key={mission.id}
                      onClick={() => openMission(mission.id)}
                      style={{ cursor: 'pointer' }}
                    >
                      <div>
                        <b>{mission.title}</b>
                        <small>{mission.summary}</small>
                      </div>

                      <span className="status">
                        {mission.status.toUpperCase()}
                      </span>
                    </div>
                  ))
                ) : (
                  <p className="muted">No missions have been created yet.</p>
                )}
              </section>

              {missionDetail && (
                <section className="panel">
                  <PanelTitle
                    title={`Mission #${missionDetail.mission.id} details`}
                    tag={missionDetail.mission.status.toUpperCase()}
                  />

                  <h3>{missionDetail.mission.title}</h3>
                  <p>{missionDetail.mission.summary}</p>

                  <h3>Agent execution records</h3>

                  {missionDetail.activities?.length ? (
                    missionDetail.activities.map((activity: AnyObj) => (
                      <div className="event" key={activity.id}>
                        <span className="eventline" />
                        <div>
                          <b>{activity.agent}</b>
                          <p>{activity.message}</p>
                          <small>
                            {new Date(activity.created_at).toLocaleString()}
                          </small>
                        </div>
                        <span className="done">
                          {activity.status.toUpperCase()}
                        </span>
                      </div>
                    ))
                  ) : (
                    <p className="muted">No activity records found.</p>
                  )}
                </section>
              )}
            </>
          )}

          {/* ------------------------------------------------
              RISK INTELLIGENCE - UPDATED
          ------------------------------------------------ */}

          {page === 'Risk Intelligence' && (
            <section className="panel">
              <PanelTitle
                title="Risk intelligence"
                tag={`${allRisks.length} DETECTED RISKS`}
              />

              <div className="statgrid">
                <Stat
                  label="LOW STOCK"
                  value={lowStockRisks.length}
                  icon={<Package />}
                  note="Products below reorder point"
                  tone="warn"
                />

                <Stat
                  label="EXPIRING"
                  value={expiringRisks.length}
                  icon={<AlertTriangle />}
                  note="Expiring within 30 days"
                />

                <Stat
                  label="EXPIRED"
                  value={expiredRisks.length}
                  icon={<AlertTriangle />}
                  note="Past expiry date"
                  tone="warn"
                />

                <Stat
                  label="OVERSTOCK"
                  value={overstockRisks.length}
                  icon={<Boxes />}
                  note="Excess inventory"
                />
              </div>

              {allRisks.length > 0 ? (
                allRisks.map((risk, index) => (
                  <div
                    className="productrow"
                    key={`${risk.product_id}-${index}`}
                  >
                    <div>
                      <b>{risk.product_name || 'Unknown Product'}</b>

                      <small>
                        SKU: {risk.sku || 'N/A'}
                        {' · '}
                        Stock: {risk.current_stock ?? 'N/A'}
                        {' · '}
                        Reorder point: {risk.reorder_point ?? 'N/A'}
                        {' · '}
                        Coverage: {risk.stock_coverage_days ?? 'N/A'} days
                      </small>

                      {Array.isArray(risk.reasons) &&
                        risk.reasons.map((reason: string, i: number) => (
                          <small key={i}>• {reason}</small>
                        ))}
                    </div>

                    <span className="risk">
                      {risk.risk_level || 'UNKNOWN'}
                    </span>
                  </div>
                ))
              ) : (
                <p className="muted">
                  No inventory risks detected by the current risk rules.
                </p>
              )}
            </section>
          )}

          {/* ------------------------------------------------
              APPROVALS
          ------------------------------------------------ */}

          {page === 'Approvals' && (
            <section className="panel">
              <PanelTitle
                title="Human-in-the-loop approvals"
                tag={`${approvals.length} TOTAL RECORDS`}
              />

              {approvals.length > 0 ? (
                approvals.map(approval => {
                  const details = approval.details
                  const items = (
                    typeof details === 'object' &&
                    details !== null &&
                    Array.isArray(details.items)
                  ) ? details.items : []

                  return (
                    <div className="approval" key={approval.id}>
                      <div>
                        <h3>{approval.title}</h3>

                        <p>
                          Approval ID: #{approval.id} ·
                          Mission ID: #{approval.mission_id}
                        </p>

                        <span className={`status ${approval.status}`}>
                          {String(approval.status || 'unknown').toUpperCase()}
                        </span>

                        {typeof details === 'object' && details !== null ? (
                          <div style={{ marginTop: 15 }}>
                            {items.length > 0 ? (
                              <>
                                <h4>Replenishment proposal</h4>

                                {items.map((item: AnyObj, index: number) => (
                                  <div
                                    key={`${item.product_id}-${index}`}
                                    className="productrow"
                                  >
                                    <div>
                                      <b>{item.product_name || 'Product'}</b>

                                      <small>
                                        SKU: {item.sku || 'N/A'} ·
                                        Supplier: {item.supplier_name || 'N/A'}
                                      </small>

                                      <small>
                                        Current stock: {item.current_stock ?? 'N/A'} ·
                                        Reorder point: {item.reorder_point ?? 'N/A'}
                                      </small>

                                      <small>
                                        Target stock: {item.target_stock ?? 'N/A'} ·
                                        Suggested quantity: {item.suggested_quantity ?? 'N/A'}
                                      </small>

                                      <small>
                                        Estimated unit cost: ₹
                                        {Number(item.estimated_unit_cost || 0).toLocaleString('en-IN')}
                                      </small>
                                    </div>

                                    <div>
                                      <b>
                                        ₹{Number(item.estimated_total_cost || 0).toLocaleString('en-IN')}
                                      </b>
                                    </div>
                                  </div>
                                ))}

                                <h4>
                                  Total estimated cost: ₹
                                  {Number(details.total_estimated_cost || 0).toLocaleString('en-IN')}
                                </h4>
                              </>
                            ) : (
                              <p>
                                {details.execution_status || 'No replenishment items'}
                              </p>
                            )}
                          </div>
                        ) : (
                          <p style={{ whiteSpace: 'pre-wrap' }}>
                            {details || 'No additional details available.'}
                          </p>
                        )}

                        <small>
                          Created: {approval.created_at
                            ? new Date(approval.created_at).toLocaleString()
                            : 'Not available'}
                        </small>
                      </div>

                      {approval.status === 'pending' && (
                        <div className="actions">
                          <button
                            className="approve"
                            disabled={busy}
                            onClick={() => approvalAction(approval.id, 'approve')}
                          >
                            Approve
                          </button>

                          <button
                            className="reject"
                            disabled={busy}
                            onClick={() => approvalAction(approval.id, 'reject')}
                          >
                            Reject
                          </button>
                        </div>
                      )}
                    </div>
                  )
                })
              ) : (
                <p className="muted">
                  No approvals available. Run the Supplier Crisis mission to generate a proposal.
                </p>
              )}
            </section>
          )}

          {/* ------------------------------------------------
              INVENTORY
          ------------------------------------------------ */}

          {page === 'Inventory' && (
            <section className="panel">
              <div className="paneltitle">
                <h2>Product inventory</h2>

                <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
                  <span>{products.length} PRODUCTS</span>

                  <button
                    className="primary"
                    onClick={startAddProduct}
                  >
                    <Plus size={15} />
                    Add Product
                  </button>
                </div>
              </div>

              {showProductForm && (
                <form
                  onSubmit={saveProduct}
                  style={{
                    padding: 18,
                    margin: '15px 0',
                    border: '1px solid #343b50',
                    borderRadius: 10,
                    display: 'grid',
                    gridTemplateColumns: 'repeat(auto-fit,minmax(180px,1fr))',
                    gap: 12,
                  }}
                >
                  <h3 style={{ gridColumn: '1 / -1' }}>
                    {editingId ? 'Edit Product' : 'Add New Product'}
                  </h3>

                  {(
                    [
                      ['sku', 'SKU'],
                      ['name', 'Product Name'],
                      ['category', 'Category'],
                      ['stock', 'Current Stock'],
                      ['reorder_point', 'Reorder Point'],
                      ['unit_cost', 'Unit Cost'],
                      ['daily_demand', 'Daily Demand'],
                      ['expiry_date', 'Expiry Date'],
                    ] as const
                  ).map(([field, label]) => (
                    <label key={field} style={{ display: 'grid', gap: 6 }}>
                      <span>{label}</span>

                      <input
                        required={field !== 'expiry_date'}
                        type={
                          field === 'expiry_date'
                            ? 'date'
                            : ['stock', 'reorder_point', 'unit_cost', 'daily_demand'].includes(field)
                            ? 'number'
                            : 'text'
                        }
                        min={
                          ['stock', 'reorder_point', 'unit_cost', 'daily_demand'].includes(field)
                            ? 0
                            : undefined
                        }
                        step={
                          ['unit_cost', 'daily_demand'].includes(field)
                            ? '0.01'
                            : '1'
                        }
                        value={productForm[field]}
                        onChange={event => {
                          const value = event.target.value

                          setProductForm(previous => ({
                            ...previous,
                            [field]:
                              ['stock', 'reorder_point', 'unit_cost', 'daily_demand'].includes(field)
                                ? Number(value)
                                : value,
                          }))
                        }}
                        style={{
                          padding: 10,
                          borderRadius: 6,
                          border: '1px solid #424a60',
                          background: '#171c2b',
                          color: 'white',
                        }}
                      />
                    </label>
                  ))}

                  <div
                    style={{
                      gridColumn: '1 / -1',
                      display: 'flex',
                      gap: 10,
                    }}
                  >
                    <button
                      className="primary"
                      type="submit"
                      disabled={savingProduct}
                    >
                      {savingProduct ? 'Saving...' : editingId ? 'Update Product' : 'Save Product'}
                    </button>

                    <button
                      type="button"
                      className="reject"
                      onClick={() => setShowProductForm(false)}
                    >
                      <X size={14} /> Cancel
                    </button>
                  </div>
                </form>
              )}

              <div className="tablewrap">
                <table>
                  <thead>
                    <tr>
                      <th>SKU</th>
                      <th>PRODUCT</th>
                      <th>CATEGORY</th>
                      <th>ON HAND</th>
                      <th>REORDER POINT</th>
                      <th>UNIT COST</th>
                      <th>ACTIONS</th>
                    </tr>
                  </thead>

                  <tbody>
                    {products.map(product => (
                      <tr key={product.id}>
                        <td>{product.sku}</td>
                        <td>{product.name}</td>
                        <td>{product.category}</td>
                        <td>{product.stock}</td>
                        <td>{product.reorder_point}</td>
                        <td>₹{product.unit_cost}</td>

                        <td>
                          <div style={{ display: 'flex', gap: 8 }}>
                            <button
                              className="iconbtn"
                              title="Edit product"
                              onClick={() => startEditProduct(product)}
                            >
                              <Pencil size={15} />
                            </button>

                            <button
                              className="iconbtn"
                              title="Delete product"
                              onClick={() => deleteProduct(product)}
                            >
                              <Trash2 size={15} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>

                {!products.length && (
                  <p className="muted">No products found.</p>
                )}
              </div>
            </section>
          )}

          {/* ------------------------------------------------
              SYSTEM
          ------------------------------------------------ */}

          {page === 'System' && (
            <>
              <section className="panel">
                <PanelTitle title="System status" tag="LIVE CHECK" />

                <div className="systeminfo">
                  <p>
                    <b>Backend:</b> {system.backend || 'Checking...'}
                  </p>

                  <p>
                    <b>Database:</b> {system.database || 'Checking...'}
                  </p>

                  <p>
                    <b>Application:</b> {system.application || 'VERDISTOCK X'}
                  </p>

                  <p>
                    <b>Configured agents:</b> {system.agents_configured ?? 7}
                  </p>

                  <p>
                    <b>Frontend:</b> React + Vite
                  </p>

                  <p>
                    <b>Backend framework:</b> FastAPI
                  </p>

                  <p>
                    <b>Agent orchestration:</b> Existing LangGraph workflow
                  </p>

                  <p>
                    <b>External suppliers:</b> Seeded demonstration data
                  </p>
                </div>

                <button
                  className="primary"
                  onClick={() => load(true)}
                >
                  <RefreshCw size={15} /> Check System Again
                </button>
              </section>

              <section className="panel">
                <PanelTitle title="Supplier records" tag={`${suppliers.length} SUPPLIERS`} />

                {suppliers.length ? (
                  suppliers.map(supplier => (
                    <div className="productrow" key={supplier.id}>
                      <div>
                        <b>{supplier.name}</b>
                        <small>
                          Reliability: {(supplier.reliability * 100).toFixed(0)}%
                          {' · '}
                          Lead time: {supplier.lead_time_days} days
                        </small>
                      </div>

                      <span className="status">
                        {supplier.status.toUpperCase()}
                      </span>
                    </div>
                  ))
                ) : (
                  <p className="muted">No supplier records found.</p>
                )}
              </section>

              <section className="panel">
                <PanelTitle title="Audit activity" tag="RECENT EVENTS" />

                {activities.slice(0, 10).map(activity => (
                  <div className="event" key={activity.id}>
                    <span className="eventline" />
                    <div>
                      <b>{activity.agent}</b>
                      <p>{activity.message}</p>
                    </div>
                    <span className="done">{activity.status}</span>
                  </div>
                ))}
              </section>
            </>
          )}

          <footer>
            VERDISTOCK X
            <span>Autonomous inventory intelligence · Local development build</span>
          </footer>
        </div>
      </main>
    </div>
  )
}

function Stat({ label, value, icon, note, tone }: any) {
  return (
    <div className="stat">
      <div className={`staticon ${tone || ''}`}>{icon}</div>
      <small>{label}</small>
      <strong>{value}</strong>
      <p>{note}</p>
    </div>
  )
}

function PanelTitle({ title, tag }: any) {
  return (
    <div className="paneltitle">
      <h2>{title}</h2>
      <span>{tag}</span>
    </div>
  )
}
