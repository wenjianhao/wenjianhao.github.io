---
title: "Automatic Trading Platform"
date: 2026-03-09
author: Wenjian Hao
project_group: "Personal Projects"
summary: "Project goal: Designed and developed an automatic trading platform for quantitative strategy research and execution. The platform integrates data ingestion, signal generation, portfolio construction, risk control, and performance evaluation in a reproducible workflow."
media: "/projects/pics/trading_flow_chart.png?v=be81f56a"
---

An automated trading system needs more than a rule for when to buy or sell. It must turn incoming market data into actionable signals, apply risk controls before submitting orders, and reconcile what actually happened after execution.

I designed and developed this platform to connect those stages in a modular workflow for quantitative strategy research and execution. Separating data acquisition, strategy logic, and execution makes the system easier to inspect, test, and extend without coupling every component to a particular strategy or broker.

[View the source code](https://github.com/wenjianhao/Automatical-Trading-Platform)

## System architecture

The platform is organized into three stages: data acquisition, a strategy engine, and an execution layer. The diagram below shows how information moves through the system and how execution records feed back into the data workflow.

<figure style="text-align: center;">
  <img src="/projects/pics/trading_flow_chart.png?v=be81f56a" alt="Automatic trading platform flow chart" style="max-width: 100%; height: auto;">
  <figcaption><em>Fig. 1: Automatic trading platform architecture.</em></figcaption>
</figure>

### Data acquisition

Market data is requested for the selected symbols and timeframes, cleaned, and stored for downstream use. Keeping this stage separate gives the strategy engine a consistent input and makes data-processing issues easier to distinguish from strategy behavior.

### Strategy engine

User-defined rules are evaluated against the processed data. When the trading criteria are satisfied, the engine generates trade commands; otherwise, it continues evaluating incoming observations. Signal generation is kept separate from order submission so that strategy logic can be examined independently of execution.

### Risk controls and execution

Trade commands pass through risk management before reaching the broker interface. The execution layer submits orders, monitors their status, and updates portfolio records after fills are confirmed. Distinguishing an intended trade from a confirmed fill is essential for keeping the system's records aligned with execution outcomes.

## Feedback and evaluation

The platform logs trade activity and records performance for subsequent review. This feedback connects the decisions made by the strategy engine with the outcomes produced by the execution layer, supporting diagnosis and iteration across the workflow.

The project's contribution is the integration of these components into a transparent research and execution pipeline. It provides a structure for evaluating strategies and refining their implementation; it does not, by itself, establish the profitability of any particular strategy.
