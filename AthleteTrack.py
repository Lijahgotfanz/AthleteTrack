import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from pathlib import Path

DB = Path(__file__).with_name('athletetrack.db')

class Tracker:
    def __init__(self, root, db=DB):
        self.root = root
        self.conn = sqlite3.connect(db)
        self.conn.execute('CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, title TEXT NOT NULL, category TEXT, deadline TEXT, priority TEXT, completed INTEGER DEFAULT 0)')
        self.conn.commit()
        root.title('AthleteTrack | Student-Athlete Academic Tracker')
        root.geometry('900x550')
        root.minsize(720, 450)
        self.selected = None
        self.fields = [tk.StringVar(), tk.StringVar(value='Assignment'), tk.StringVar(value=date.today().isoformat()), tk.StringVar(value='Medium')]
        self.categories = ['Assignment', 'Exam', 'Practice', 'Game', 'Other']
        main = ttk.Frame(root, padding=20); main.pack(fill='both', expand=True)
        ttk.Label(main, text='AthleteTrack', font=('Arial', 26, 'bold')).pack(anchor='w')
        ttk.Label(main, text='Manage academics and athletics in one place.').pack(anchor='w')
        self.stats = ttk.Label(main, font=('Arial', 13)); self.stats.pack(anchor='w', pady=15)
        form = ttk.Frame(main); form.pack(fill='x')
        for i, label in enumerate(['Task name', 'Category', 'Deadline (YYYY-MM-DD)', 'Priority']):
            ttk.Label(form, text=label).grid(row=0, column=i, sticky='w', padx=4)
        ttk.Entry(form, textvariable=self.fields[0], width=28).grid(row=1,column=0,padx=4,sticky='ew')
        ttk.Combobox(form,textvariable=self.fields[1],values=self.categories,state='readonly',width=13).grid(row=1,column=1,padx=4)
        ttk.Entry(form,textvariable=self.fields[2],width=20).grid(row=1,column=2,padx=4)
        ttk.Combobox(form,textvariable=self.fields[3],values=['High','Medium','Low'],state='readonly',width=10).grid(row=1,column=3,padx=4)
        form.columnconfigure(0,weight=1)
        buttons=ttk.Frame(main); buttons.pack(fill='x',pady=12)
        for label, action in [('Add task',self.add),('Save changes',self.edit),('Delete task',self.delete),('Toggle completed',self.toggle),('Clear form',self.clear)]:
            ttk.Button(buttons,text=label,command=action).pack(side='left',padx=3)
        filters=ttk.Frame(main); filters.pack(fill='x',pady=5)
        ttk.Label(filters,text='Filter category:').pack(side='left')
        self.filter=tk.StringVar(value='All')
        combo=ttk.Combobox(filters,textvariable=self.filter,values=['All']+self.categories,state='readonly'); combo.pack(side='left',padx=8); combo.bind('<<ComboboxSelected>>',lambda e:self.refresh())
        columns=('title','category','deadline','priority','status')
        self.tree=ttk.Treeview(main,columns=columns,show='headings',selectmode='browse')
        for col,width in zip(columns,[260,120,130,90,110]):
            self.tree.heading(col,text=col.title()); self.tree.column(col,width=width)
        self.tree.pack(fill='both',expand=True); self.tree.bind('<<TreeviewSelect>>',self.select)
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.refresh()
    def values(self):
        title,category,deadline,priority=[v.get().strip() for v in self.fields]
        if not title: messagebox.showerror('Invalid task','Enter a task name.'); return None
        try:
            if date.fromisoformat(deadline).isoformat()!=deadline: raise ValueError()
        except ValueError: messagebox.showerror('Invalid date','Use YYYY-MM-DD.'); return None
        return title,category,deadline,priority
    def add(self):
        values=self.values()
        if values: self.conn.execute('INSERT INTO tasks(title,category,deadline,priority) VALUES (?,?,?,?)',values); self.save()
    def edit(self):
        if self.selected is None: messagebox.showinfo('Select task','Select a task first.'); return
        values=self.values()
        if values: self.conn.execute('UPDATE tasks SET title=?,category=?,deadline=?,priority=? WHERE id=?',(*values,self.selected)); self.save()
    def delete(self):
        if self.selected is not None and messagebox.askyesno('Delete task','Delete the selected task?'):
            self.conn.execute('DELETE FROM tasks WHERE id=?',(self.selected,)); self.save()
    def toggle(self):
        if self.selected is not None:
            self.conn.execute('UPDATE tasks SET completed=1-completed WHERE id=?',(self.selected,)); self.save()
    def save(self):
        self.conn.commit(); self.clear(); self.refresh()
    def clear(self):
        self.selected=None
        for field,value in zip(self.fields,['','Assignment',date.today().isoformat(),'Medium']): field.set(value)
        for item in self.tree.selection(): self.tree.selection_remove(item)
    def select(self,event=None):
        items=self.tree.selection()
        if not items: self.selected=None; return
        self.selected=int(items[0]); row=self.conn.execute('SELECT title,category,deadline,priority FROM tasks WHERE id=?',(self.selected,)).fetchone()
        if row:
            for field,value in zip(self.fields,row): field.set(value)
    def refresh(self):
        self.selected=None
        for item in self.tree.get_children(): self.tree.delete(item)
        query='SELECT * FROM tasks'; args=()
        if self.filter.get()!='All': query+=' WHERE category=?'; args=(self.filter.get(),)
        for id,title,category,deadline,priority,completed in self.conn.execute(query+' ORDER BY deadline,id',args):
            self.tree.insert('', 'end', iid=str(id),values=(title,category,deadline,priority,'Completed' if completed else 'Pending'))
        total,done,exams=self.conn.execute("SELECT COUNT(*), COALESCE(SUM(completed),0), COALESCE(SUM(CASE WHEN category='Exam' AND completed=0 AND deadline>=? THEN 1 ELSE 0 END),0) FROM tasks",(date.today().isoformat(),)).fetchone()
        self.stats.config(text=f'Total tasks: {total}     |     Completed: {done}     |     Upcoming exams: {exams}     |     Progress: {round(100*done/total) if total else 0}%')
    def close(self):
        self.conn.close(); self.root.destroy()

if __name__=='__main__':
    root=tk.Tk(); Tracker(root); root.mainloop()
