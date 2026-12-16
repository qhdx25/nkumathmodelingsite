import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import AccessControlView from '@/views/access/AccessControlView.vue'

const { accessApi, initialMatrix } = vi.hoisted(() => {
  const initialMatrix = {
    identities: [
      {
        key: 'student',
        name: '学生',
        description: '普通在校学生',
        sort_order: 10,
        is_builtin: true,
        permission_keys: ['teams.view'],
      },
      {
        key: 'website_operator',
        name: '网站运维管理员',
        description: '维护平台账号、权限和基础配置',
        sort_order: 90,
        is_builtin: true,
        permission_keys: ['teams.view', 'permissions.manage', 'users.manage'],
      },
    ],
    permissions: [
      {
        key: 'teams.view',
        module: 'teams',
        action: 'view',
        name: '查看组队平台',
        description: '查看团队、招募与成员信息',
        sort_order: 10,
      },
      {
        key: 'documents.create',
        module: 'documents',
        action: 'create',
        name: '创建文档',
        description: '上传文档并转换为 Markdown',
        sort_order: 150,
      },
      {
        key: 'permissions.manage',
        module: 'permissions',
        action: 'manage',
        name: '调整权限矩阵',
        description: '动态调整身份对应的业务权限',
        sort_order: 200,
      },
      {
        key: 'users.manage',
        module: 'users',
        action: 'manage',
        name: '管理用户',
        description: '调整账号状态和附加身份',
        sort_order: 180,
      },
    ],
  }
  return {
    initialMatrix,
    accessApi: {
      matrix: vi.fn(),
      users: vi.fn(),
      updatePermissions: vi.fn(),
      updateUserIdentities: vi.fn(),
    },
  }
})

vi.mock('@/api', () => ({ accessApi }))

describe('AccessControlView', () => {
  beforeEach(() => {
    accessApi.matrix.mockResolvedValue(structuredClone(initialMatrix))
    accessApi.users.mockResolvedValue({ items: [], total: 0, skip: 0, limit: 50 })
    accessApi.updatePermissions.mockImplementation(
      async (identityKey: string, permissionKeys: string[]) => ({
        ...structuredClone(initialMatrix),
        identities: initialMatrix.identities.map((item) =>
          item.key === identityKey
            ? { ...item, permission_keys: [...permissionKeys] }
            : { ...item },
        ),
      }),
    )
  })

  it('toggles a permission and saves the matrix as a website operator', async () => {
    const wrapper = mount(AccessControlView, {
      global: { plugins: [ElementPlus] },
    })
    await flushPromises()

    const row = wrapper
      .findAll('.permission-row')
      .find((item) => item.text().includes('查看组队平台'))
    expect(row).toBeTruthy()
    expect(row!.element.tagName).toBe('DIV')
    expect(row!.findAll('label label')).toHaveLength(0)

    const checkbox = row!.find('input[type="checkbox"]')
    expect((checkbox.element as HTMLInputElement).checked).toBe(true)
    await checkbox.setValue(false)
    await flushPromises()
    expect((checkbox.element as HTMLInputElement).checked).toBe(false)

    const saveButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('保存当前身份'))
    expect(saveButton).toBeTruthy()
    await saveButton!.trigger('click')
    await flushPromises()

    expect(accessApi.updatePermissions).toHaveBeenCalledWith('student', [])
  })
})
