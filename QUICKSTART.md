# ⚡ Quick Start

## 1️⃣ Install (1 minute)

```bash
pip install -r requirements.txt
```

## 2️⃣ Configure (30 seconds)

Create a `.env` file:
```bash
echo "OPENAI_API_KEY=sk-your-key-here" > .env
```

## 3️⃣ Run (immediately)

```bash
python main.py
```

Select a workflow:
- **1** = Book medical appointment
- **2** = Order products online  
- **3** = Create support ticket

## 🧪 Test It

```bash
bash run_tests.sh
```

Should see: `✅ ALL TEST SUITES PASSED!`

## 💡 What Next?

- Read [README.md](README.md) for full documentation
- Check `workflows/` folder for YAML examples
- Look at `tests/` for test examples
- Modify a workflow and see what happens!

## 🆘 Troubleshooting

**Error: OPENAI_API_KEY not set**
```bash
export OPENAI_API_KEY="sk-your-key"
```

**Tests failing?**
```bash
cd tests
python test_graph.py  # No API key needed - tests structure only
```

**Want to see how it works?**
1. Open `workflows/appointment_booking.yml` - see the workflow definition
2. Open `agent.py` - see the generic engine that runs it
3. Open `tests/test_live.py` - see how tests work

That's it! 🎉

