# 住院床位多智能体博弈仿真系统 - 算法说明

## 1. 床位分配算法

### 1.1 基础分配流程

当有床位请求到达时，系统按以下优先级顺序分配床位：

1. **同科室优先**：首先在请求科室的床位中查找可用床位
2. **公共床位次之**：同科室无床位时，查找公共可用床位
3. **任意床位最后**：仍无床位时，在任意可用床位中分配

### 1.2 分配算法伪代码

```
function allocate_beds():
    # 获取所有待处理请求，按紧迫度和等待时间排序
    pending_requests = sort_by_urgency(environment.pending_requests)

    for request in pending_requests:
        if available_beds > 0:
            # 分配床位
            bed = bed_pool.allocate_bed(
                occupant_id=request.agent_id,
                department=request.agent.department
            )
            if bed:
                update_statistics(allocation=True)
                record_allocation_event(request, bed)
            else:
                update_statistics(rejection=True)
        else:
            # 无可用床位，请求进入等待队列
            add_to_waiting_queue(request)
```

## 2. 冲突检测算法

### 2.1 重床检测 (Double Booking)

检测同一床位在相同时段被多次分配：

```
function detect_double_booking():
    for each time_step in allocation_history:
        bed_allocations = group_by_bed(allocation_history[time_step])
        for bed_id, allocations in bed_allocations:
            if len(allocations) > 1:
                report_conflict(DoubleBooking, bed_id, allocations)
```

### 2.2 优先级冲突检测 (Priority Conflict)

检测低优先级请求先于高优先级被处理的情况：

```
function detect_priority_conflict():
    for each allocation_event:
        higher_priority_requests = filter_by_priority(
            pending_requests,
            min_priority=current_priority + 1
        )
        if higher_priority_requests:
            report_conflict(PriorityConflict, allocation_event)
```

### 2.3 公平性违规检测 (Fairness Violation)

使用基尼系数衡量科室间床位分配的公平性：

```
function detect_fairness_violation():
    # 计算各科室床位分配基尼系数
    allocations_per_dept = get_allocations_by_department()
    gini_coeff = calculate_gini(allocations_per_dept)

    if gini_coeff > FAIRNESS_THRESHOLD:
        report_conflict(FairnessViolation, gini_coeff)
```

## 3. Agent 决策策略

### 3.1 激进策略 (Aggressive)

**特征**：
- 优先级加成：+0.2
- 请求频率：高（每步都尝试请求）
- 触发条件：宽松，只要有可用床位就请求

```
function AggressiveStrategy.should_request():
    priority_boost = 0.2
    effective_priority = base_priority + priority_boost

    # 只要有可用床位且有待处理需求就请求
    return available_beds > 0 and pending_demand > 0
```

### 3.2 保守策略 (Conservative)

**特征**：
- 优先级惩罚：-0.1
- 请求频率：低（有空闲且有紧急需求才请求）
- 触发条件：严格，等待时间超过阈值才请求

```
function ConservativeStrategy.should_request():
    priority_penalty = 0.1
    effective_priority = base_priority - priority_penalty

    # 只有当等待时间超过阈值或有极高紧迫度才请求
    wait_threshold = 5  # 步
    return waiting_time > wait_threshold or urgency > 0.9
```

### 3.3 公平策略 (Fairness)

**特征**：
- 轮询机制：跟踪上次请求时间步，均摊请求机会
- 优先级动态调整：考虑其他 Agent 请求历史
- 触发条件：综合评估

```
function FairnessStrategy.should_request():
    # 计算轮询权重
    round_weight = 1.0 / (current_step - last_request_step + 1)

    # 计算公平性权重
    fairness_weight = 1.0 / (agent_total_requests + 1)

    # 综合判断
    should_request = (
        round_weight > MIN_ROUND_WEIGHT and
        fairness_weight > MIN_FAIRNESS_WEIGHT and
        pending_demand > 0
    )

    return should_request
```

## 4. 统计指标计算

### 4.1 床位利用率

```
utilization_rate = occupied_beds / total_beds
```

### 4.2 请求满足率

```
satisfaction_rate = fulfilled_requests / total_requests
```

### 4.3 公平性指数（基尼系数）

```
gini_coeff = (
    sum(|allocations_i - allocations_j|)
    for all pairs i,j
) / (2 * n * sum(allocations))
```

### 4.4 冲突率

```
conflict_rate = conflicts / total_allocations
```

## 5. 仿真参数调优建议

### 5.1 床位数影响

- 床位数增加 → 冲突率降低，利用率降低
- 建议：根据医院实际情况和峰值需求设置

### 5.2 到达率影响

- 到达率增加 → 冲突率先增后稳，满足率先增后降
- 建议：观察历史数据，设置合理的请求到达率

### 5.3 科室数影响

- 科室数增加 → 竞争加剧，冲突率上升
- 建议：确保床位数与科室数匹配
