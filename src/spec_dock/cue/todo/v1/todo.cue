// The human-task record specdock.todo/v1 (epic-00547 D-02, D-05; iss-00549 D-08).
//
// `spec-dock todo check` validates every record of a catalog at once:
//   cue vet -c -d '#Records' todo.cue json: -   with {"<path from the catalog>": <record>, ...} on standard input.
// The rules are the same as spec_dock.runtime.domain.todo_record.validate; tests/fixtures/todo/ binds the two.
// Every struct is open (`...`): a field a later version adds is not an error and is kept by the CLI.
package todo

import (
	"list"
	"strings"
	"time"
)

#Records: [string]: #Todo

#Time:    time.Time & =~"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$"
#Text:    string & =~"\\S"
#Title:   #Text & !~"[\n\r]" & strings.MaxRunes(200)
#Effort:  string & =~"^[1-9][0-9]*(m|h|d)$"
#ScopeID: string & =~"^(init|epic|iss)-([0-9]{5}|[1-9][0-9]{5,})$"
#By:      "agent" | "human"

#Option: {
	key!:  string & =~"^[A-Za-z0-9][A-Za-z0-9_.-]*$"
	text!: #Text
	...
}

#Resolution: {
	at!:     #Time
	by!:     #By
	role!:   string | null
	choice!: string | null
	note!:   string | null
	record!: string | null
	...
}

#Subtask: {
	id!:         string & =~"^t-[0-9a-hjkmnp-tv-z]{4}\\.[1-9][0-9]*$"
	title!:      #Title
	status!:     "open" | "done" | "cancelled"
	created_at!: #Time
	updated_at!: #Time
	resolution!: null | #Resolution
	if status == "open" {
		resolution: null
	}
	if status == "done" || status == "cancelled" {
		resolution: #Resolution & {choice: null}
	}
	if status == "cancelled" {
		resolution: note: #Text
	}
	...
}

#History: {
	at!:     #Time
	by!:     #By
	role!:   string | null
	action!: "added" | "updated" | "done" | "snoozed" | "cancelled" | "reopened" | "subtask_added" | "subtask_done" | "subtask_cancelled" | "subtask_reopened" | "subtask_updated" | "answered" | "answer_edited" | "answer_collected"
	target!: string | null
	note!:   string | null
	fields!: [...string]
	reasked?: true
	if reasked != _|_ {
		action!: "updated"
	}
	if action == "answered" || action == "answer_edited" || action == "answer_collected" || reasked != _|_ {
		at!:     !~"^0000-"
		role!:   null
		target!: null
		fields!: []
		if action == "answer_collected" {
			by!:            "agent"
			note!:          null
			collection_id!: string & =~"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
		}
		if action != "answer_collected" {
			if action == "updated" {
				by!:   "agent"
				note!: strings.MaxRunes(200) & !~"[\u000a-\u000d\u001c-\u001e\u0085\u2028\u2029]"
			}
			if action != "updated" {
				by!: "human"
			}
			note!:          string & !~"\u0000" & =~"[^\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]"
			collection_id?: string & !~"(?s)^"
		}
	}
	...
}

#Todo: {
	schema!:     "specdock.todo/v1"
	id!:         string & =~"^t-[0-9a-hjkmnp-tv-z]{4}$"
	title!:      #Title
	kind!:       "decide" | "check" | "operate" | "act" | "todo" | "checklist"
	status!:     "open" | "answered" | "snoozed" | "done" | "cancelled"
	created_at!: #Time
	updated_at!: #Time
	origin!: {
		by!:   #By
		role!: string | null
		...
	}
	body!: string | null
	options!: [...#Option]
	recommendation!: null | {
		key!:    string
		reason!: #Text
		...
	}
	reply_to!:     string | null
	effort!:       null | #Effort
	due!:          #Time
	snooze_until!: null | #Time
	scopes!: {
		related!: [...#ScopeID]
		blocks!: [...#ScopeID]
		...
	}
	links!: [...#Text]
	tags!: [...#Text]
	subtasks!: [...#Subtask]
	resolution!: null | #Resolution
	history!: [...#History]

	_codes: {answered: "A", answer_edited: "E", answer_collected: "C", updated: "R"}
	_events: strings.Join([for h in history if list.Contains(["answered", "answer_edited", "answer_collected"], h.action) || h.reasked != _|_ {_codes[h.action]}], "") & =~"^(AE*CR?)*(AE*)?$"
	_receipts: [for h in history if h.action == "answer_collected" {h.collection_id}] & list.UniqueItems()
	if _events != "" {
		snooze_until!: null
		status:        !="snoozed"
	}
	if _events =~ "R$" {
		status: "open" | "cancelled"
		if status == "cancelled" {
			if history[len(history)-1].superseded_by == _|_ {
				status: "open"
			}
			_last: history[len(history)-1] & {
				action: "cancelled"
				note: #Text
				superseded_by!: string & =~"^t-[0-9a-hjkmnp-tv-z]{4}$"
			}
			_last: {superseded_by: !=id}
		}
	}
	if status == "answered" {
		resolution!: null
		_events:     =~"[AE]$"
	}
	if status != "answered" {
		_events: !~"[AE]$"
	}

	_optionKeys: [for o in options {o.key}] & list.UniqueItems()
	_subtaskIDs: [for s in subtasks {s.id}] & list.UniqueItems()
	_subtaskParent: {for i, s in subtasks {"\(i)": strings.HasPrefix(s.id, id+".") & true}}

	if recommendation != null {
		_recommendationKnown: list.Contains(_optionKeys, recommendation.key) & true
	}
	if origin.by == "agent" {
		kind: !="todo"
		origin: role: #Text
		body:     #Text
		reply_to: #Text
		effort:   #Effort
		if kind == "decide" {
			options: list.MinItems(2)
			recommendation: {...}
		}
	}
	if status == "snoozed" {
		snooze_until!: #Time
	}
	if status == "open" || status == "snoozed" {
		resolution!: null
	}
	if status == "done" || status == "cancelled" {
		resolution!: #Resolution
		if resolution.choice != null {
			_choiceKnown: list.Contains(_optionKeys, resolution.choice) & true
		}
	}
	if status == "cancelled" {
		resolution!: note: #Text
	}
	...
}
