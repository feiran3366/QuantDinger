import { ChildProcess, spawn } from 'child_process'
import { app } from 'electron'
import { getFlaskExecutablePath, getAppDataDir, getResourcesDir } from './paths'

const FLASK_PORT = 5888
const HEALTH_CHECK_INTERVAL = 500
const MAX_HEALTH_CHECKS = 60

export class FlaskManager {
  private flaskProcess: ChildProcess | null = null
  private port: number = FLASK_PORT

  async start(): Promise<void> {
    const dataDir = getAppDataDir()
    const pythonPath = getFlaskExecutablePath()

    console.log(`Starting Flask: ${pythonPath}, dataDir=${dataDir}`)

    const args = app.isPackaged
      ? ['--port', this.port.toString(), '--data-dir', dataDir]
      : ['-m', 'app', '--port', this.port.toString()]

    this.flaskProcess = spawn(pythonPath, args, {
      cwd: app.isPackaged ? undefined : getResourcesDir(),
      env: {
        ...process.env,
        AXIQUANT_DATA_DIR: dataDir,
        FLASK_PORT: this.port.toString(),
      },
      stdio: ['pipe', 'pipe', 'pipe'],
    })

    this.flaskProcess.stdout?.on('data', (data: Buffer) => {
      console.log(`[Flask] ${data.toString().trim()}`)
    })

    this.flaskProcess.stderr?.on('data', (data: Buffer) => {
      console.error(`[Flask] ${data.toString().trim()}`)
    })

    this.flaskProcess.on('exit', (code) => {
      console.log(`Flask process exited with code ${code}`)
    })

    await this.waitForHealth()
  }

  private async waitForHealth(): Promise<void> {
    for (let i = 0; i < MAX_HEALTH_CHECKS; i++) {
      try {
        const response = await fetch(`http://localhost:${this.port}/api/health`)
        if (response.ok) {
          console.log('Flask is ready')
          return
        }
      } catch {
        // Flask not yet ready
      }
      await new Promise(resolve => setTimeout(resolve, HEALTH_CHECK_INTERVAL))
    }
    throw new Error('Flask failed to start within 30s timeout')
  }

  stop(): void {
    if (this.flaskProcess) {
      this.flaskProcess.kill('SIGTERM')
      this.flaskProcess = null
    }
  }
}