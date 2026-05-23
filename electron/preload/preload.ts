import { contextBridge } from 'electron'

contextBridge.exposeInMainWorld('axiquant', {
  platform: process.platform,
  versions: {
    node: process.versions.node,
    chrome: process.versions.chrome,
    electron: process.versions.electron,
  },
})